# psutil 7.2.2: API reference for intelkb

- Package: `psutil` version **7.2.2** (installed in the build venv; the bundle locks the same version)
- Import as: `psutil`
- Licence: BSD-3-Clause
- Summary: Cross-platform lib for process and system monitoring.
- Homepage: https://github.com/giampaolo/psutil

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/psutil/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `psutil` | intelkb/isolate.py:89, intelkb/isolate.py:225, intelkb/pipeline.py:383, intelkb/pipeline.py:392 |
| `psutil.BELOW_NORMAL_PRIORITY_CLASS` | intelkb/pipeline.py:385 |
| `psutil.Process` | intelkb/isolate.py:96, intelkb/isolate.py:232, intelkb/pipeline.py:384, intelkb/pipeline.py:393 |

## Names intelkb uses

### `psutil.BELOW_NORMAL_PRIORITY_CLASS` (int)


```text
int([x]) -> integer
int(x, base=10) -> integer

Convert a number or string to an integer, or return 0 if no arguments
are given.  If x is a number, return x.__int__().  For floating-point
numbers, this truncates towards zero.

If x is not a number or if base is given, then x must be a string,
bytes, or bytearray instance representing an integer literal in the
given base.  The literal can be preceded by '+' or '-' and be surrounded
by whitespace.  The base defaults to 10.  Valid bases are 0 and 2-36.
Base 0 means to interpret the base from the string as an integer literal.
>>> int('0b100', base=0)
4
```

### `psutil.Process` (class)

Source: `psutil/__init__.py:285`.

Signature: `Process(pid=None)`

```text
Represents an OS process with the given PID.
If PID is omitted current process PID (os.getpid()) is used.
Raise NoSuchProcess if PID does not exist.

Note that most of the methods of this class do not make sure that
the PID of the process being queried has been reused. That means
that you may end up retrieving information for another process.

The only exceptions for which process identity is pre-emptively
checked and guaranteed are:

 - parent()
 - children()
 - nice() (set)
 - ionice() (set)
 - rlimit() (set)
 - cpu_affinity (set)
 - suspend()
 - resume()
 - send_signal()
 - terminate()
 - kill()

To prevent this problem for all other methods you can use
is_running() before querying the process.
```

Public members:


#### `Process.__init__(self, pid=None)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Process.as_dict(self, attrs=None, ad_value=None)` (name used in intelkb)

```text
Utility method returning process information as a
hashable dictionary.
If *attrs* is specified it must be a list of strings
reflecting available Process class' attribute names
(e.g. ['cpu_times', 'name']) else all public (read
only) attributes are assumed.
*ad_value* is the value which gets assigned in case
AccessDenied or ZombieProcess exception is raised when
retrieving that particular process information.
```

#### `Process.children(self, recursive=False)` (name used in intelkb)

```text
Return the children of this process as a list of Process
instances, pre-emptively checking whether PID has been reused.
If *recursive* is True return all the parent descendants.

Example (A == this process):

 A ─┐
    │
    ├─ B (child) ─┐
    │             └─ X (grandchild) ─┐
    │                                └─ Y (great grandchild)
    ├─ C (child)
    └─ D (child)

>>> import psutil
>>> p = psutil.Process()
>>> p.children()
B, C, D
>>> p.children(recursive=True)
B, X, Y, C, D

Note that in the example above if process X disappears
process Y won't be listed as the reference to process A
is lost.
```

#### `Process.cmdline(self)`

```text
The command line this process has been called with.
```

#### `Process.connections(self, kind='inet')`

```text
connections() is deprecated and will be removed; use net_connections() instead
```

#### `Process.cpu_affinity(self, cpus=None)`

```text
Get or set process CPU affinity.
If specified, *cpus* must be a list of CPUs for which you
want to set the affinity (e.g. [0, 1]).
If an empty list is passed, all egible CPUs are assumed
(and set).
(Windows, Linux and BSD only).
```

#### `Process.cpu_percent(self, interval=None)`

```text
Return a float representing the current process CPU
utilization as a percentage.

When *interval* is 0.0 or None (default) compares process times
to system CPU times elapsed since last call, returning
immediately (non-blocking). That means that the first time
this is called it will return a meaningful 0.0 value.

When *interval* is > 0.0 compares process times to system CPU
times elapsed before and after the interval (blocking).

In this case is recommended for accuracy that this function
be called with at least 0.1 seconds between calls.

A value > 100.0 can be returned in case of processes running
multiple threads on different CPU cores.

The returned value is explicitly NOT split evenly between
all available logical CPUs. This means that a busy loop process
running on a system with 2 logical CPUs will be reported as
having 100% CPU utilization instead of 50%.

Examples:

  >>> import psutil
  >>> p = psutil.Process(os.getpid())
  >>> # blocking
  >>> p.cpu_percent(interval=1)
  2.0
  >>> # non-blocking (percentage since last call)
  >>> p.cpu_percent(interval=None)
  2.9
  >>>
```

#### `Process.cpu_times(self)`

```text
Return a (user, system, children_user, children_system)
namedtuple representing the accumulated process time, in
seconds.
This is similar to os.times() but per-process.
On macOS and Windows children_user and children_system are
always set to 0.
```

#### `Process.create_time(self)`

```text
The process creation time as a floating point number
expressed in seconds since the epoch (seconds since January 1,
1970, at midnight UTC). The return value, which is cached after
first call, is based on the system clock, which means it may be
affected by changes such as manual adjustments or time
synchronization (e.g. NTP).
```

#### `Process.cwd(self)`

```text
Process current working directory as an absolute path.
```

#### `Process.environ(self)` (name used in intelkb)

```text
The environment variables of the process as a dict.  Note: this
might not reflect changes made after the process started.
```

#### `Process.exe(self)`

```text
The process executable as an absolute path.
May also be an empty string.
The return value is cached after first call.
```

#### `Process.io_counters(self)`

```text
Return process I/O statistics as a
(read_count, write_count, read_bytes, write_bytes)
namedtuple.
Those are the number of read/write calls performed and the
amount of bytes read and written by the process.
```

#### `Process.ionice(self, ioclass=None, value=None)`

```text
Get or set process I/O niceness (priority).

On Linux *ioclass* is one of the IOPRIO_CLASS_* constants.
*value* is a number which goes from 0 to 7. The higher the
value, the lower the I/O priority of the process.

On Windows only *ioclass* is used and it can be set to 2
(normal), 1 (low) or 0 (very low).

Available on Linux and Windows > Vista only.
```

#### `Process.is_running(self)`

```text
Return whether this process is running.

It also checks if PID has been reused by another process, in
which case it will remove the process from `process_iter()`
internal cache and return False.
```

#### `Process.kill(self)` (name used in intelkb)

```text
Kill the current process with SIGKILL pre-emptively checking
whether PID has been reused.
```

#### `Process.memory_full_info(self)`

```text
This method returns the same information as memory_info(),
plus, on some platform (Linux, macOS, Windows), also provides
additional metrics (USS, PSS and swap).
The additional metrics provide a better representation of actual
process memory usage.

Namely USS is the memory which is unique to a process and which
would be freed if the process was terminated right now.

It does so by passing through the whole process address.
As such it usually requires higher user privileges than
memory_info() and is considerably slower.
```

#### `Process.memory_info(self)` (name used in intelkb)

```text
Return a namedtuple with variable fields depending on the
platform, representing memory information about the process.

The "portable" fields available on all platforms are `rss` and `vms`.

All numbers are expressed in bytes.
```

#### `Process.memory_maps(self, grouped=True)`

```text
Return process' mapped memory regions as a list of namedtuples
whose fields are variable depending on the platform.

If *grouped* is True the mapped regions with the same 'path'
are grouped together and the different memory fields are summed.

If *grouped* is False every mapped region is shown as a single
entity and the namedtuple will also include the mapped region's
address space ('addr') and permission set ('perms').
```

#### `Process.memory_percent(self, memtype='rss')`

```text
Compare process memory to total physical system memory and
calculate process memory utilization as a percentage.
*memtype* argument is a string that dictates what type of
process memory you want to compare against (defaults to "rss").
The list of available strings can be obtained like this:

>>> psutil.Process().memory_info()._fields
('rss', 'vms', 'shared', 'text', 'lib', 'data', 'dirty', 'uss', 'pss')
```

#### `Process.name(self)` (name used in intelkb)

```text
The process name. The return value is cached after first call.
```

#### `Process.net_connections(self, kind='inet')`

```text
Return socket connections opened by process as a list of
(fd, family, type, laddr, raddr, status) namedtuples.
The *kind* parameter filters for connections that match the
following criteria:

+------------+----------------------------------------------------+
| Kind Value | Connections using                                  |
+------------+----------------------------------------------------+
| inet       | IPv4 and IPv6                                      |
| inet4      | IPv4                                               |
| inet6      | IPv6                                               |
| tcp        | TCP                                                |
| tcp4       | TCP over IPv4                                      |
| tcp6       | TCP over IPv6                                      |
| udp        | UDP                                                |
| udp4       | UDP over IPv4                                      |
| udp6       | UDP over IPv6                                      |
| unix       | UNIX socket (both UDP and TCP protocols)           |
| all        | the sum of all the possible families and protocols |
+------------+----------------------------------------------------+
```

#### `Process.nice(self, value=None)` (name used in intelkb)

```text
Get or set process niceness (priority).
```

#### `Process.num_ctx_switches(self)`

```text
Return the number of voluntary and involuntary context
switches performed by this process.
```

#### `Process.num_handles(self)`

```text
Return the number of handles opened by this process
(Windows only).
```

#### `Process.num_threads(self)`

```text
Return the number of threads used by this process.
```

#### `Process.oneshot(self)`

```text
Utility context manager which considerably speeds up the
retrieval of multiple process information at the same time.

Internally different process info (e.g. name, ppid, uids,
gids, ...) may be fetched by using the same routine, but
only one information is returned and the others are discarded.
When using this context manager the internal routine is
executed once (in the example below on name()) and the
other info are cached.

The cache is cleared when exiting the context manager block.
The advice is to use this every time you retrieve more than
one information about the process. If you're lucky, you'll
get a hell of a speedup.

>>> import psutil
>>> p = psutil.Process()
>>> with p.oneshot():
...     p.name()  # collect multiple info
...     p.cpu_times()  # return cached value
...     p.cpu_percent()  # return cached value
...     p.create_time()  # return cached value
...
>>>
```

#### `Process.open_files(self)`

```text
Return files opened by process as a list of
(path, fd) namedtuples including the absolute file name
and file descriptor number.
```

#### `Process.parent(self)` (name used in intelkb)

```text
Return the parent process as a Process object pre-emptively
checking whether PID has been reused.
If no parent is known return None.
```

#### `Process.parents(self)` (name used in intelkb)

```text
Return the parents of this process as a list of Process
instances. If no parents are known return an empty list.
```
- `pid` property (name used in intelkb): The process PID.

#### `Process.ppid(self)`

```text
The process parent PID.
On Windows the return value is cached after first call.
```

#### `Process.resume(self)`

```text
Resume process execution with SIGCONT pre-emptively checking
whether PID has been reused.
On Windows this has the effect of resuming all process threads.
```

#### `Process.send_signal(self, sig)`

```text
Send a signal *sig* to process pre-emptively checking
whether PID has been reused (see signal module constants) .
On Windows only SIGTERM is valid and is treated as an alias
for kill().
```

#### `Process.status(self)` (name used in intelkb)

```text
The process current status as a STATUS_* constant.
```

#### `Process.suspend(self)`

```text
Suspend process execution with SIGSTOP pre-emptively checking
whether PID has been reused.
On Windows this has the effect of suspending all process threads.
```

#### `Process.terminate(self)`

```text
Terminate the process with SIGTERM pre-emptively checking
whether PID has been reused.
On Windows this is an alias for kill().
```

#### `Process.threads(self)`

```text
Return threads opened by process as a list of
(id, user_time, system_time) namedtuples representing
thread id and thread CPU times (user/system).
On OpenBSD this method requires root access.
```

#### `Process.username(self)`

```text
The name of the user that owns the process.
On UNIX this is calculated by using *real* process uid.
```

#### `Process.wait(self, timeout=None)` (name used in intelkb)

```text
Wait for process to terminate, and if process is a children
of os.getpid(), also return its exit code, else None.
On Windows there's no such limitation (exit code is always
returned).

If the process is already terminated, immediately return None
instead of raising NoSuchProcess.

If *timeout* (in seconds) is specified and process is still
alive, raise TimeoutExpired.

If *timeout=0* either return immediately or raise
TimeoutExpired (non-blocking).

To wait for multiple Process objects use psutil.wait_procs().
```


## Modules intelkb imports from: public names

### `psutil`

```text
psutil is a cross-platform library for retrieving information on
running processes and system utilization (CPU, memory, disks, network,
sensors) in Python. Supported platforms:

 - Linux
 - Windows
 - macOS
 - FreeBSD
 - OpenBSD
 - NetBSD
 - Sun Solaris
 - AIX

Supported Python versions are cPython 3.6+ and PyPy.
```

- `ABOVE_NORMAL_PRIORITY_CLASS` (int)
- `AF_LINK` (AddressFamily)
- `AIX` (bool)
- `AccessDenied` (class): Exception raised when permission to perform an action is denied.
- `BELOW_NORMAL_PRIORITY_CLASS` (int)
- `BSD` (bool)
- `CONN_CLOSE` (str)
- `CONN_CLOSE_WAIT` (str)
- `CONN_CLOSING` (str)
- `CONN_DELETE_TCB` (str)
- `CONN_ESTABLISHED` (str)
- `CONN_FIN_WAIT1` (str)
- `CONN_FIN_WAIT2` (str)
- `CONN_LAST_ACK` (str)
- `CONN_LISTEN` (str)
- `CONN_NONE` (str)
- `CONN_SYN_RECV` (str)
- `CONN_SYN_SENT` (str)
- `CONN_TIME_WAIT` (str)
- `Error` (class): Base exception class. All other psutil exceptions inherit from this one.
- `FREEBSD` (bool)
- `HIGH_PRIORITY_CLASS` (int)
- `IDLE_PRIORITY_CLASS` (int)
- `IOPRIO_HIGH` (IOPriority)
- `IOPRIO_LOW` (IOPriority)
- `IOPRIO_NORMAL` (IOPriority)
- `IOPRIO_VERYLOW` (IOPriority)
- `LINUX` (bool)
- `MACOS` (bool)
- `NETBSD` (bool)
- `NIC_DUPLEX_FULL` (NicDuplex)
- `NIC_DUPLEX_HALF` (NicDuplex)
- `NIC_DUPLEX_UNKNOWN` (NicDuplex)
- `NORMAL_PRIORITY_CLASS` (int)
- `NoSuchProcess` (class): Exception raised when a process with a certain PID doesn't or no longer exists.
- `OPENBSD` (bool)
- `OSX` (bool)
- `POSIX` (bool)
- `POWER_TIME_UNKNOWN` (BatteryTime)
- `POWER_TIME_UNLIMITED` (BatteryTime)
- `Popen` (class): Same as subprocess.Popen, but in addition it provides all psutil.Process methods in a single class. For the following methods which are common to both classes, psutil implementation takes precedence:
- `Process` (class): Represents an OS process with the given PID. If PID is omitted current process PID (os.getpid()) is used. Raise NoSuchProcess if PID does not exist.
- `REALTIME_PRIORITY_CLASS` (int)
- `STATUS_DEAD` (str)
- `STATUS_DISK_SLEEP` (str)
- `STATUS_IDLE` (str)
- `STATUS_LOCKED` (str)
- `STATUS_PARKED` (str)
- `STATUS_RUNNING` (str)
- `STATUS_SLEEPING` (str)
- `STATUS_STOPPED` (str)
- `STATUS_TRACING_STOP` (str)
- `STATUS_WAITING` (str)
- `STATUS_WAKING` (str)
- `STATUS_ZOMBIE` (str)
- `SUNOS` (bool)
- `TimeoutExpired` (class): Raised on Process.wait(timeout) if timeout expires and process is still alive.
- `WINDOWS` (bool)
- `ZombieProcess` (class): Exception raised when querying a zombie process. This is raised on macOS, BSD and Solaris only, and not always: depending on the query the OS may be able to succeed anyway. On Linux all zombie process
- `boot_time()` (function): Return the system boot time expressed in seconds since the epoch (seconds since January 1, 1970, at midnight UTC). The returned value is based on the system clock, which means it may be affected by ch
- `cpu_count(logical=True)` (function): Return the number of logical CPUs in the system (same as os.cpu_count()).
- `cpu_freq(percpu=False)` (function): Return CPU frequency as a namedtuple including current, min and max frequency expressed in Mhz.
- `cpu_percent(interval=None, percpu=False)` (function): Return a float representing the current system-wide CPU utilization as a percentage.
- `cpu_stats()` (function): Return CPU statistics.
- `cpu_times(percpu=False)` (function): Return system-wide CPU times as a namedtuple. Every CPU time represents the seconds the CPU has spent in the given mode. The namedtuple's fields availability varies depending on the platform:
- `cpu_times_percent(interval=None, percpu=False)` (function): Same as cpu_percent() but provides utilization percentages for each specific CPU time as is returned by cpu_times(). For instance, on Linux we'll get:
- `disk_io_counters(perdisk=False, nowrap=True)` (function): Return system disk I/O statistics as a namedtuple including the following fields:
- `disk_partitions(all=False)` (function): Return mounted partitions as a list of (device, mountpoint, fstype, opts) namedtuple. 'opts' field is a raw string separated by commas indicating mount options which may vary depending on the platform
- `disk_usage(path)` (function): Return disk usage statistics about the given *path* as a namedtuple including total, used and free space expressed in bytes plus the percentage usage.
- `getloadavg()` (function): Return the number of processes in the system run queue averaged over the last 1, 5, and 15 minutes respectively as a tuple.
- `heap_info()` (function): Return low-level heap statistics from the C heap allocator (glibc).
- `heap_trim()` (function): Request that the underlying allocator free any unused memory it's holding in the heap (typically small `malloc()` allocations).
- `net_connections(kind='inet')` (function): Return system-wide socket connections as a list of (fd, family, type, laddr, raddr, status, pid) namedtuples. In case of limited privileges 'fd' and 'pid' may be set to -1 and None respectively. The *
- `net_if_addrs()` (function): Return the addresses associated to each NIC (network interface card) installed on the system as a dictionary whose keys are the NIC names and value is a list of namedtuples for each address assigned t
- `net_if_stats()` (function): Return information about each NIC (network interface card) installed on the system as a dictionary whose keys are the NIC names and value is a namedtuple with the following fields:
- `net_io_counters(pernic=False, nowrap=True)` (function): Return network I/O statistics as a namedtuple including the following fields:
- `pid_exists(pid)` (function): Return True if given PID exists in the current process list. This is faster than doing "pid in psutil.pids()" and should be preferred.
- `pids()` (function): Return a list of current running PIDs.
- `process_iter(attrs=None, ad_value=None)` (function): Return a generator yielding a Process instance for all running processes.
- `sensors_battery()` (function): Return battery information. If no battery is installed returns None.
- `swap_memory()` (function): Return system swap memory statistics as a namedtuple including the following fields:
- `users()` (function): Return users currently connected on the system as a list of namedtuples including the following fields.
- `version_info` (tuple)
- `virtual_memory()` (function): Return statistics about system memory usage as a namedtuple including the following fields, expressed in bytes:
- `wait_procs(procs, timeout=None, callback=None)` (function): Convenience function which waits for a list of processes to terminate.
- `win_service_get(name)` (function): Get a Windows service by *name*. Raise NoSuchProcess if no service with such name exists.
- `win_service_iter()` (function): Return a generator yielding a WindowsService instance for all Windows services installed.
