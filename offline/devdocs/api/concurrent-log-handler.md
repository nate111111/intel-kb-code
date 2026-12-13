# concurrent-log-handler 0.9.31: API reference for intelkb

- Package: `concurrent-log-handler` version **0.9.31** (installed in the build venv; the bundle locks the same version)
- Import as: `concurrent_log_handler`
- Licence: Apache-2.0
- Summary: RotatingFileHandler replacement with concurrency, gzip and Windows support. Size and time based rotation.
- Homepage: https://github.com/Preston-Landers/concurrent-log-handler

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/concurrent-log-handler/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `concurrent_log_handler.ConcurrentRotatingFileHandler` | intelkb/logsetup.py:26 |

## Names intelkb uses

### `concurrent_log_handler.ConcurrentRotatingFileHandler` (class)

Source: `concurrent_log_handler/__init__.py:118`.

Signature: `ConcurrentRotatingFileHandler(filename: Union[str, os.PathLike], mode: str = 'a', maxBytes: int = 0, backupCount: int = 0, encoding: Optional[str] = None, debug: bool = False, delay: None = None, use_gzip: bool = False, owner: Optional[Tuple[str, str]] = None, chmod: Optional[int] = None, umask: Optional[int] = None, newline: Optional[str] = None, terminator: str = '\n', unicode_error_policy: str = 'ignore', lock_file_directory: Optional[str] = None, keep_file_open: bool = True)`

```text
Handler for logging to a set of files, which switches from one file to the
next when the current file reaches a certain size. Multiple processes can
write to the log file concurrently, but this may mean that the file will
exceed the given size.
```

Public members:


#### `ConcurrentRotatingFileHandler.__init__(self, filename: Union[str, os.PathLike], mode: str = 'a', maxBytes: int = 0, backupCount: int = 0, encoding: Optional[str] = None, debug: bool = False, delay: None = None, use_gzip: bool = False, owner: Optional[Tuple[str, str]] = None, chmod: Optional[int] = None, umask: Optional[int] = None, newline: Optional[str] = None, terminator: str = '\n', unicode_error_policy: str = 'ignore', lock_file_directory: Optional[str] = None, keep_file_open: bool = True)` (name used in intelkb)

```text
Open the specified file and use it as the stream for logging.

        :param filename: name of the log file to output to.
        :param mode: write mode: defaults to 'a' for text append
        :param maxBytes: rotate the file at this size in bytes
        :param backupCount: number of rotated files to keep before deleting.
            Avoid setting this very high, probably 20 or less, and prefer setting maxBytes higher.
            A very large number of rollover files can slow down the rollover enough to cause
            problems due to the mass file renaming while the main lock is held.
        :param encoding: text encoding for logfile
        :param debug: add extra debug statements to this class (for development)
        :param delay: DEPRECATED: value is ignored
        :param use_gzip: automatically gzip rotated logs if available.
        :param owner: 2 element sequence with (user owner, group owner) of log files.  (Unix only)
        :param chmod: permission of log files.  (Unix only)
        :param umask: umask settings to temporarily make when creating log files.
            This is an alternative to chmod. It is mainly for Unix systems but
            can also be used on Windows. The Windows security model is more complex
            and this is not the same as changing access control entries.
        :param newline: None (default): use CRLF on Windows, LF on Unix. Set to '' for
        no translation, in which case the 'terminator' argument determines the lin
... (docstring cut; full text in the package source or upstream/)
```

#### `ConcurrentRotatingFileHandler.acquire(self)` (name used in intelkb)

```text
Acquire the I/O thread lock.
```

#### `ConcurrentRotatingFileHandler.addFilter(self, filter)`

```text
Add the specified filter to this handler.
```

#### `ConcurrentRotatingFileHandler.atomic_open(self, file_path: str) -> _io.TextIOWrapper`


#### `ConcurrentRotatingFileHandler.baseLockFilename(baseFilename: str) -> Tuple[str, str]`


#### `ConcurrentRotatingFileHandler.close(self) -> None` (name used in intelkb)

```text
Close log stream and stream_lock.
```

#### `ConcurrentRotatingFileHandler.createLock(self)`

```text
Acquire a thread lock for serializing access to the underlying I/O.
```

#### `ConcurrentRotatingFileHandler.doRollover(self) -> None`

```text
Do a rollover, as described in __init__().
```

#### `ConcurrentRotatingFileHandler.do_gzip(self, input_filename: str) -> None`


#### `ConcurrentRotatingFileHandler.do_open(self, mode: Optional[str] = None) -> _io.TextIOWrapper`

```text
Open the current base file with the (original) mode and encoding.
Return the resulting stream.

Note:  Copied from stdlib.  Added option to override 'mode'
```

#### `ConcurrentRotatingFileHandler.do_write(self, msg: str) -> None`

```text
Handling writing an individual record; we do a fresh open every time
if not keeping the file open, otherwise reuse the existing stream.
This assumes emit() has already locked the file.
```

#### `ConcurrentRotatingFileHandler.emit(self, record: logging.LogRecord) -> None`

```text
Emit a record.

Override from parent class to handle file locking for the duration of rollover and write.
This also does the formatting *before* locks are obtained, in case the format itself does
logging calls from within. Rollover also occurs while the lock is held.
```

#### `ConcurrentRotatingFileHandler.filter(self, record)`

```text
Determine if a record is loggable by consulting all the filters.

The default is to allow the record to be logged; any filter can veto
this by returning a false value.
If a filter attached to a handler returns a log record instance,
then that instance is used in place of the original log record in
any further processing of the event by that handler.
If a filter returns any other true value, the original log record
is used in any further processing of the event by that handler.

If none of the filters return false values, this method returns
a log record.
If any of the filters return a false value, this method returns
a false value.

.. versionchanged:: 3.2

   Allow filters to be just callables.

.. versionchanged:: 3.12
   Allow filters to return a LogRecord instead of
   modifying it in place.
```

#### `ConcurrentRotatingFileHandler.flush(self) -> None` (name used in intelkb)

```text
Flush the stream if it exists.
```

#### `ConcurrentRotatingFileHandler.format(self, record)` (name used in intelkb)

```text
Format the specified record.

If a formatter is set, use it. Otherwise, use the default formatter
for the module.
```

#### `ConcurrentRotatingFileHandler.getLockFilename(self, lock_file_directory: Optional[str]) -> str`

```text
Decide the lock filename. If the logfile is file.log, then we use `.__file.lock` and
not `file.log.lock`. This only removes the extension if it's `*.log`.

:param lock_file_directory: name of the directory for alternative living space of lock files
:return: the path to the lock file.
```

#### `ConcurrentRotatingFileHandler.get_name(self)`


#### `ConcurrentRotatingFileHandler.handle(self, record)` (name used in intelkb)

```text
Conditionally emit the specified logging record.

Emission depends on filters which may have been added to the handler.
Wrap the actual emission of the record with acquisition/release of
the I/O thread lock.

Returns an instance of the log record that was emitted
if it passed all filters, otherwise a false value is returned.
```

#### `ConcurrentRotatingFileHandler.handleError(self, record)`

```text
Handle errors which occur during an emit() call.

This method should be called from handlers when an exception is
encountered during an emit() call. If raiseExceptions is false,
exceptions get silently ignored. This is what is mostly wanted
for a logging system - most users will not care about errors in
the logging system, they are more interested in application errors.
You could, however, replace this with a custom handler if you wish.
The record which was being processed is passed in to this method.
```
- `name` property (name used in intelkb)
- `namer` = NoneType

#### `ConcurrentRotatingFileHandler.release(self)` (name used in intelkb)

```text
Release the I/O thread lock.
```

#### `ConcurrentRotatingFileHandler.removeFilter(self, filter)`

```text
Remove the specified filter from this handler.
```

#### `ConcurrentRotatingFileHandler.rotate(self, source, dest)`

```text
When rotating, rotate the current log.

The default implementation calls the 'rotator' attribute of the
handler, if it's callable, passing the source and dest arguments to
it. If the attribute isn't callable (the default is None), the source
is simply renamed to the destination.

:param source: The source filename. This is normally the base
               filename, e.g. 'test.log'
:param dest:   The destination filename. This is normally
               what the source is rotated to, e.g. 'test.log.1'.
```

#### `ConcurrentRotatingFileHandler.rotation_filename(self, default_name)`

```text
Modify the filename of a log file when rotating.

This is provided so that a custom filename can be provided.

The default implementation calls the 'namer' attribute of the
handler, if it's callable, passing the default name to
it. If the attribute isn't callable (the default is None), the name
is returned unchanged.

:param default_name: The default name for the log file.
```
- `rotator` = NoneType

#### `ConcurrentRotatingFileHandler.setFormatter(self, fmt)` (name used in intelkb)

```text
Set the formatter for this handler.
```

#### `ConcurrentRotatingFileHandler.setLevel(self, level)` (name used in intelkb)

```text
Set the logging level of this handler.  level must be an int or a str.
```

#### `ConcurrentRotatingFileHandler.setStream(self, stream)`

```text
Sets the StreamHandler's stream to the specified value,
if it is different.

Returns the old stream, if the stream was changed, or None
if it wasn't.
```

#### `ConcurrentRotatingFileHandler.set_name(self, name)`


#### `ConcurrentRotatingFileHandler.shouldRollover(self, record: logging.LogRecord) -> bool`

```text
Determine if rollover should occur.

For those that are keeping track. This differs from the standard
library's RotatingLogHandler class. Because there is no promise to keep
the file size under maxBytes we ignore the length of the current record.
TODO: should we reconsider this and make it more exact?
```
- `terminator` = str


## Modules intelkb imports from: public names

### `concurrent_log_handler`

```text
concurrent_log_handler: A smart replacement for the standard RotatingFileHandler

ConcurrentRotatingFileHandler:  This class is a log handler which is a drop-in
replacement for the python standard log handler 'RotateFileHandler', the primary
difference being that this handler will continue to write to the same file if
the file cannot be rotated for some reason, whereas the RotatingFileHandler will
strictly adhere to the maximum file size.  Unfortunately, if you are using the
RotatingFileHandler on Windows, you will find that once an attempted rotation
fails, all subsequent log messages are dropped.  The other major advantage of
this module is that multiple processes can safely write to a single log file.

To put it another way:  This module's top priority is preserving your log
records, whereas the standard library attempts to limit disk usage, which can
potentially drop log messages. If you are trying to determine which module to
use, there are number of considerations: What is most important: strict disk
space usage or preservation of log messages? What OSes are you supporting? Can
you afford to have processes blocked by file locks?

Concurrent access is handled by using file locks, which should ensure that log
messages are not dropped or clobbered. This means that a file lock is acquired
and released for every log message that is written to disk. (On Windows, you may
also run into a temporary situation where the log file must be opened and closed
for each log message.) Thi
... (docstring cut; full text in the package source or upstream/)
```

- `ConcurrentRotatingFileHandler` (class): Handler for logging to a set of files, which switches from one file to the next when the current file reaches a certain size. Multiple processes can write to the log file concurrently, but this may me
- `ConcurrentTimedRotatingFileHandler` (class): A time-based rotating log handler that supports concurrent access across multiple processes or hosts (using logs on a shared network drive).
