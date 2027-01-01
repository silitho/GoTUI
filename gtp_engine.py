"""Minimal GTP (Go Text Protocol) client.

Speaks the line-based protocol used by GNU Go, Pachi, KataGo, Leela Zero, etc.
Protocol shape (see https://www.lysator.liu.se/~gunnar/gtp/):

    -> command args...
    <- = [id] response text
    <- (blank line terminates the response)

or on error:

    <- ? [id] error message
    <- (blank line)

Also supports the KataGo/Leela-Zero style streaming analysis extensions
(``kata-analyze`` / ``lz-analyze``), which don't follow the normal
request/response shape: the engine keeps emitting ``info ...`` lines with no
blank-line terminator until it receives *any* further input, at which point
it finally closes out the analyze command's response and then processes
whatever was sent next. See ``GTPEngine.stream_analyze``.

Line reading design: a single persistent background thread continuously
reads lines from the engine's stdout into a thread-safe queue for the whole
lifetime of the process. All read operations - bounded or unbounded - just
pull from that one queue. This is deliberate: an earlier version spawned a
fresh reader thread per read attempt to implement timeouts, but if a read
timed out, that thread kept blocking on the real readline() in the
background: a *second* call would then spawn *another* concurrent reader on
the same stream, and the two would race for whichever data arrived next,
silently corrupting/reordering the protocol stream. A single persistent
reader avoids that class of bug entirely - timeouts just mean "the queue
didn't have a line yet", never "stop and reread from the pipe again".
"""

from __future__ import annotations

import collections
import queue
import re
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Callable

#: Bumped whenever GTPEngine's public interface changes in a way app.py
#: depends on (new/changed method signatures, new return shapes, ...).
#: app.py checks this at startup so a mismatched pair of files (e.g. only
#: one of the two got updated) fails with a clear message instead of a
#: raw TypeError/AttributeError deep inside some call.
API_VERSION = 6

#: How many lines of the engine's stderr are kept.
STDERR_LINES = 40


class EngineError(RuntimeError):
    """Raised when the engine process dies or misbehaves."""


@dataclass
class GTPResponse:
    """One parsed GTP response: `ok` is False for a "?"-prefixed error
    reply, `text` is the payload with the status marker/id stripped (what
    callers normally want), and `raw` is the full unparsed response
    including that marker, kept around for diagnostics/logging."""

    ok: bool
    text: str
    raw: str


_RESPONSE_HEAD = re.compile(r"^([=?])(\d*)\s?(.*)$", re.S)


class GTPEngine:
    """Spawns a GTP-speaking engine binary and lets you send it commands."""

    #: How long to wait for any single expected response while starting or
    #: stopping a streaming analysis, before giving up. This is separate
    #: from `duration` (the deliberate collection window) - it's just a
    #: safety net so a protocol mismatch with a given engine produces a
    #: clear error instead of hanging forever.
    ANALYZE_HANDSHAKE_TIMEOUT = 8.0

    def __init__(self, path: str, args: list[str] | None = None):
        """`path`/`args` are stored but the process isn't spawned yet -
        call `start()` separately, so a caller can decide when (and can
        catch its EngineError without the constructor itself being able
        to fail for that reason)."""
        self.path = path
        self.args = args or []
        self.proc: subprocess.Popen | None = None
        self._lines: "queue.Queue[str]" = queue.Queue()
        self._reader_thread: threading.Thread | None = None
        self._eof = threading.Event()
        #: set after a timeout: the late answer would be taken for the next one
        self._timed_out = False
        #: The engine's latest stderr lines, for diagnostics.
        self._stderr: "collections.deque[str]" = collections.deque(maxlen=STDERR_LINES)
        self._stderr_thread: threading.Thread | None = None

    def start(self) -> None:
        """Spawn the engine process and start the background reader
        thread. Only raises for the binary itself not existing - a
        process that spawns but then exits almost immediately (e.g. a
        bad model/config argument) isn't caught here; check `is_alive()`
        shortly after calling this if that distinction matters."""
        try:
            self.proc = subprocess.Popen(
                [self.path, *self.args],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                errors="replace",  # a stray byte must not end a reader thread
                bufsize=1,  # line buffered
            )
        except FileNotFoundError as exc:
            raise EngineError(
                f"Engine binary '{self.path}' not found. Is it installed and on PATH?"
            ) from exc
        except OSError as exc:  # not executable, a directory, the wrong format
            raise EngineError(f"Cannot start engine '{self.path}': {exc.strerror or exc}") from exc
        self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
        self._reader_thread.start()
        self._stderr_thread = threading.Thread(target=self._stderr_loop, daemon=True)
        self._stderr_thread.start()

    def _stderr_loop(self) -> None:
        """Reads stderr for as long as the engine runs. Without this the
        pipe fills up and a talkative engine blocks in the middle of a
        command."""
        assert self.proc is not None and self.proc.stderr is not None
        try:
            for line in iter(lambda: self.proc.stderr.readline(4096), ""):
                self._stderr.append(line)
        except Exception:
            pass

    def _reader_loop(self) -> None:
        """Runs in a dedicated background thread for the engine's whole
        lifetime, continuously moving lines from stdout into the queue."""
        assert self.proc is not None and self.proc.stdout is not None
        try:
            for line in iter(self.proc.stdout.readline, ""):
                self._lines.put(line)
        except Exception:
            pass
        finally:
            self._eof.set()
            # Wake up anything blocked on an unbounded get() - without this,
            # a caller waiting forever (timeout=None, the normal case for
            # ordinary commands) would never learn the engine is gone, since
            # nothing would ever be queued again otherwise.
            self._lines.put("")

    def is_alive(self) -> bool:
        """True if the process was started and hasn't exited yet. Checks
        the OS-level exit status (`poll()`), not just whether `start()`
        was ever called - so this correctly goes False the moment the
        process actually dies, without needing a read/write to notice."""
        return self.proc is not None and self.proc.poll() is None

    # -- low-level helpers ------------------------------------------------

    def _write(self, command: str) -> None:
        """Send one line to the engine's stdin. Does not read any
        response - callers pair this with `_read_response()`/`_readline()`
        themselves, since some commands (streaming analyze) intentionally
        don't want a response read immediately after writing."""
        assert self.proc is not None and self.proc.stdin is not None
        try:
            self.proc.stdin.write(command.strip() + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            # A broken pipe on write almost always means the process just
            # died (closed its end) - attach stderr for diagnosis, same as
            # we already do for a failed *read* in this situation. Without
            # this, a write-side crash (e.g. hit while sending the
            # follow-up command that interrupts a streaming analysis)
            # reported no diagnostic at all, unlike an otherwise-identical
            # crash caught on the read side.
            raise self._crash_error(f"failed writing to engine: {exc}") from exc

    def read_stderr(self) -> str:
        """The last lines the engine wrote to stderr. Useful for diagnosing
        a process that spawned successfully but then died almost
        immediately - e.g. a bad model/config path."""
        if self._stderr_thread is not None and self.proc is not None and self.proc.poll() is not None:
            self._stderr_thread.join(timeout=1.0)  # let it catch the last words
        for _ in range(3):
            try:
                return "".join(self._stderr)
            except RuntimeError:  # appended to while joining
                continue
        return ""

    def _crash_error(self, context: str) -> EngineError:
        """Build an EngineError with whatever stderr is available tacked
        on, so the person sees the engine's own diagnostic output instead
        of just "it broke"."""
        stderr = self.read_stderr()
        return EngineError(context + (f"\nstderr:\n{stderr}" if stderr else ""))

    def _readline(self, timeout: float | None) -> str:
        """Pull one line from the background reader's queue.

        timeout=None blocks indefinitely (used for normal commands, where
        we always expect an eventual reply). A numeric timeout returns ''
        if nothing arrives in time - identical to what '' would mean on
        genuine EOF, since callers already treat both the same way.
        """
        if timeout is None:
            try:
                line = self._lines.get()
            except Exception:
                return ""
        else:
            try:
                line = self._lines.get(timeout=max(0.0, timeout))
            except queue.Empty:
                return ""
        if line == "" and self._eof.is_set():
            # Genuine EOF sentinel (real protocol blank lines come through
            # as "\n", never as a truly empty string) - put it back so any
            # other/future callers also see it, rather than consuming this
            # one-shot signal ourselves.
            self._lines.put("")
        return line

    def _read_response(self, timeout: float | None = None) -> GTPResponse:
        """Read one normal (blank-line-terminated) GTP response.

        With timeout=None (the default, used for ordinary commands) this
        blocks indefinitely, same as always. Pass a number to bound the
        wait instead (used around interrupting a streaming analysis, where
        we can't fully trust every engine to follow the same handshake
        shape) - raises EngineError on timeout rather than hanging.
        """
        deadline = None if timeout is None else time.monotonic() + max(0.0, timeout)
        lines: list[str] = []
        while True:
            remaining = None if deadline is None else deadline - time.monotonic()
            if remaining is not None and remaining <= 0:
                raise EngineError("timed out waiting for a response from the engine")
            line = self._readline(remaining)
            if line == "":
                raise self._timeout_or_crash_error("timed out waiting for a response from the engine")
            if line.strip() == "" and lines:
                break
            if line.strip() == "" and not lines:
                # engines sometimes emit stray blank lines between commands
                continue
            lines.append(line.rstrip("\n"))

        raw = "\n".join(lines)
        first, *rest = raw.split("\n", 1)
        match = _RESPONSE_HEAD.match(first)
        if not match:
            return GTPResponse(ok=False, text=raw, raw=raw)

        status, _id, first_payload = match.groups()
        payload = first_payload
        if rest:
            payload = (payload + "\n" + rest[0]).strip("\n")
        return GTPResponse(ok=(status == "="), text=payload.strip("\n"), raw=raw)

    def _read_stream_end(self, timeout: float) -> None:
        """Discard everything up to and including the next blank line: what
        is still in flight of an interrupted analyze stream."""
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            line = self._readline(remaining) if remaining > 0 else ""
            if line == "":
                raise self._timeout_or_crash_error("timed out waiting for the analysis to stop")
            if not line.strip():
                return

    # -- public API ---------------------------------------------------

    def send(self, command: str, timeout: float | None = None) -> GTPResponse:
        """Send one GTP command and block until the full response arrives.
        timeout=None (default) waits forever, same as always - pass a
        number to give up after that many seconds instead (raises
        EngineError). Note: after a timeout, this engine's pipe may still
        have the abandoned response arrive later and confuse the NEXT
        read - treat the engine as compromised after a timeout and use
        restart_engine() rather than continuing to use it directly."""
        if self._timed_out:
            raise EngineError("the engine timed out earlier - use 'restart' to get a fresh one")
        if not self.is_alive():
            raise EngineError("engine is not running")
        if not command.strip():
            # GTP engines silently ignore blank lines and send no response at
            # all for them, which would make the read loop below block
            # forever. Refuse before that happens.
            raise EngineError("refusing to send an empty GTP command")
        self._write(command)
        try:
            return self._read_response(timeout=timeout)
        except EngineError:
            if timeout is not None and not self._eof.is_set():
                self._timed_out = True
            raise

    def _timeout_or_crash_error(self, context: str) -> EngineError:
        """Build the right error for a '' read result: if the engine's
        output stream has actually ended, this is a crash (include stderr
        for diagnosis); otherwise it's a genuine timeout."""
        if self._eof.is_set():
            return self._crash_error("engine terminated unexpectedly")
        return EngineError(context)

    def stream_analyze(
        self,
        command: str,
        duration: float,
        follow_up: str = "showboard",
        on_info: Callable[[str], None] | None = None,
        stop: threading.Event | None = None,
    ) -> tuple[list[str], bool, GTPResponse | None]:
        """Send a KataGo/Leela-Zero style streaming analysis command (e.g.
        ``kata-analyze b 50``), collect the raw ``info ...`` lines it emits
        for `duration` seconds, then send `follow_up` to interrupt the
        stream (any further input stops analysis) and return its response.

        Some engines (GNU Go, Pachi's `kata-analyze`, ...) don't support
        this command at all and just answer it like any other unknown GTP
        command: a normal, single, blank-line-terminated response (usually
        a "?" error) - never a stream of "info ..." lines. If we blindly
        assumed a stream and later sent `follow_up` to "interrupt" it, we'd
        read that already-finished normal response first, then block
        forever waiting for a follow_up response that will never come on
        its own. So we peek at the first line to tell the two apart.

        This is trickier than it sounds: per KataGo's own GTP extension
        spec, a *working* stream's very first line is still framed as a
        normal GTP response - it starts with the standard "=" success
        marker, immediately followed by the first "info move ..." content
        on the *same* line (e.g. "= info move D4 visits ..."). A genuinely
        unsupported command's response *also* starts with "=" or "?". So
        "does the first line start with = or ?" cannot tell the two apart
        - an earlier version of this code used exactly that check and
        would misidentify a perfectly working stream as unsupported,
        because its first line happened to carry the same leading marker.
        The actual distinguishing feature is the presence of "info "
        content: a real analyze stream always contains it (per spec),
        while a genuine "unsupported command" error never does.

        Every wait in here (the initial peek, and the post-interrupt
        handshake) is bounded by ANALYZE_HANDSHAKE_TIMEOUT, so a mismatch
        between what we assume the protocol looks like and what a
        particular engine actually does produces a clear timeout error
        instead of hanging the app forever.

        Returns (info_lines, supported, follow_up_response). `supported` is
        False if the engine doesn't seem to implement this command at all,
        in which case `follow_up_response` is None (no follow-up was sent -
        there was no stream to interrupt) and the caller should re-fetch
        anything it needs (e.g. the board) itself.

        `on_info`, if given, is called with each raw "info ..." line as it
        arrives (including the first one), letting the caller show a live
        update instead of waiting for the whole collection window to end.

        `stop`, if given, ends the collection as soon as it is set (checked
        between two lines). Only the latest line is kept then, since such a
        stream may run for a long time.
        """
        if self._timed_out:
            raise EngineError("the engine timed out earlier - use 'restart' to get a fresh one")
        if not self.is_alive():
            raise EngineError("engine is not running")
        if not command.strip():
            raise EngineError("refusing to send an empty GTP command")

        self._write(command)

        overall_deadline = time.monotonic() + self.ANALYZE_HANDSHAKE_TIMEOUT
        first_line = self._readline(self.ANALYZE_HANDSHAKE_TIMEOUT)
        if first_line == "":
            raise self._timeout_or_crash_error(
                f"engine didn't respond to '{command}' within "
                f"{self.ANALYZE_HANDSHAKE_TIMEOUT:.0f}s"
            )
        first_stripped = first_line.rstrip("\n")

        def _has_info(s: str) -> bool:
            """True if `s` contains real analysis content - the actual
            defining feature of a working stream per KataGo's spec,
            regardless of any leading GTP status marker."""
            return "info " in s or s.startswith("info")

        is_stream = _has_info(first_stripped)
        if is_stream:
            head_match = _RESPONSE_HEAD.match(first_stripped)
            content = head_match.group(3) if head_match else first_stripped
            collected = [content] if content else []
        else:
            collected = [first_stripped] if first_stripped else []

        if not is_stream:
            # Ambiguous so far: could be a genuinely short, complete
            # "unsupported command" response (e.g. "? unknown command"),
            # OR the engine might send a bare "=" as its own line before
            # streaming separate "info ..." lines afterward, rather than
            # putting the first info content on the very same line as the
            # "=". Keep reading (within the SAME overall handshake budget)
            # until either a blank line confirms "yes, that was the whole
            # short response", or "info " content shows up anywhere and
            # reclassifies this as an active stream after all.
            while True:
                remaining = overall_deadline - time.monotonic()
                if remaining <= 0:
                    raise EngineError("timed out reading the engine's response")
                line = self._readline(remaining)
                if line == "":
                    raise self._timeout_or_crash_error("timed out reading the engine's response")
                stripped = line.rstrip("\n")
                if stripped.strip() == "" and collected:
                    break  # confirmed: short, complete, non-streaming response
                if stripped.strip() == "" and not collected:
                    continue
                if _has_info(stripped):
                    # Reclassify: this IS an active stream after all - any
                    # short-response fragments seen so far (typically just
                    # a bare "=") carried no real info content, so start
                    # fresh with this line instead of keeping them.
                    is_stream = True
                    collected = [stripped]
                    break
                collected.append(stripped)

        if not is_stream:
            # A genuinely short, complete response with no "info" content
            # anywhere in it - this engine doesn't support the command.
            # There is no stream to interrupt.
            lines = collected
            raw = "\n".join(lines)
            match = _RESPONSE_HEAD.match(lines[0]) if lines else None
            if match:
                status, _id, first_payload = match.groups()
                payload = first_payload
                if len(lines) > 1:
                    payload = (payload + "\n" + "\n".join(lines[1:])).strip("\n")
                resp = GTPResponse(ok=(status == "="), text=payload.strip("\n"), raw=raw)
            else:
                resp = GTPResponse(ok=False, text=raw, raw=raw)
            return [], False, resp

        # An active analysis stream.
        info_lines: list[str] = list(collected)
        if on_info is not None:
            for l in info_lines:
                on_info(l)
        deadline = time.monotonic() + max(0.0, duration)
        while stop is None or not stop.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            line = self._readline(remaining)
            if line == "":
                break  # engine went quiet or died - stop collecting either way
            line = line.rstrip("\n")
            if line:
                if stop is not None:
                    info_lines.clear()
                info_lines.append(line)
                if on_info is not None:
                    on_info(line)

        # Any further input stops the streaming analysis. Send the
        # follow-up command to interrupt it.
        self._write(follow_up)

        # Per KataGo's own GTP extension spec, interrupting a streaming
        # analyze always produces exactly two responses: first, the
        # interrupted analyze command's own closing acknowledgment
        # (finally emitting the completion blank-line that had been
        # withheld this whole time - the spec's own words: "it will still
        # output the usual double-newline that signals a completed GTP
        # response"), and then, separately, the full response to
        # whatever command was sent to interrupt it (the interrupting
        # command still gets processed and answered normally afterward).
        # Read BOTH unconditionally - an earlier version tried to guess
        # "was that blank ack, or the real response?" from whether the
        # first read came back empty, assuming a non-empty first read
        # must already be the real response. But not every engine's
        # closing ack is actually empty; guessing wrong there permanently
        # desyncs the request/response alignment for the rest of the
        # session, since the real board response is then left unread in
        # the queue and gets wrongly consumed by whatever command happens
        # to be sent next (observed in practice: a human move played
        # right after `analyze` had the board text leak into the log
        # panel instead of the play command's own - empty - response,
        # followed by the next `showboard` misreading yet another stale
        # fragment and showing "(engine does not support showboard)").
        # The closing ack is read up to its blank line, NOT with
        # `_read_response()`: KataGo's is nothing but that blank line (its
        # "=" already led the first streamed line), which `_read_response()`
        # would skip as a stray one - and then take the follow-up's response
        # for the ack and time out waiting for a second one.
        self._read_stream_end(self.ANALYZE_HANDSHAKE_TIMEOUT)
        follow_resp = self._read_response(self.ANALYZE_HANDSHAKE_TIMEOUT)  # the real follow_up response
        return info_lines, True, follow_resp

    def kill(self) -> None:
        """Forcibly terminate the engine process without waiting on it.

        Unlike close(), this never sends a GTP command first - if the
        engine is stuck (or the pipe is wedged), sending "quit" and
        waiting for a reply would just hang again. Safe to call from any
        thread, including the main UI thread during shutdown.
        """
        if self.proc is None:
            return
        try:
            self.proc.kill()
        except Exception:
            pass
