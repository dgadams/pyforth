# Python-backed example tools

[`py-tools.fs`](py-tools.fs) defines extra words by calling Python's standard
library from PyForth `py:` blocks. Load it once in a session with:

```forth
"examples/py-tools.fs" require
```

From the repository root, run the local demonstration with:

```sh
python3 pyforth.py --script examples/py-tools-demo.fs
```

PyForth itself needs only Python's standard library. The serial words need the
optional third-party `pyserial` package:

```sh
python3 -m pip install pyserial
```

## JSON, collections and statistics

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `py-json-parse` | `( text -- object )` | Parse JSON text into Python values. |
| `py-json-format` | `( object -- text )` | Format a Python value as indented JSON text. |
| `py-counter` | `( iterable -- counts )` | Count hashable items and return a Python dictionary. |
| `py-mean` | `( numbers -- number )` | Return the arithmetic mean using `statistics.mean`. |
| `py-median` | `( numbers -- number )` | Return the median using `statistics.median`. |

For example:

```forth
"7" py-json-parse . cr
[] "red" append "blue" append "red" append py-counter . cr
[] 4 append 6 append 8 append py-mean . cr
```

`py-counter` requires hashable items. The statistics words accept an iterable
of numeric values and raise Python's normal errors for empty or invalid input.

## Paths

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `py-path-name` | `( path -- name )` | Return the final path component. |
| `py-path-parent` | `( path -- parent )` | Return the parent path as text. |
| `py-path-suffix` | `( path -- suffix )` | Return the final suffix, including its leading dot. |
| `py-path-exists?` | `( path -- flag )` | Report whether a path exists. |

These words use `pathlib.Path` but return strings or a Boolean when the result
does not need to remain a path object.

## HTTP client

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `py-http-get` | `( url timeout -- status body )` | Make a GET request and decode its body using the response charset, falling back to UTF-8. |
| `py-http-json` | `( url timeout -- status object )` | Make a GET request and parse the response body as JSON. |

Timeouts are seconds. Connection failures, HTTP error statuses and invalid
JSON raise Python exceptions. These calls access the network and can block
until the timeout expires.

```forth
"https://example.com/" 5 py-http-get .s
```

The status and body remain on the stack; use `DROP` or other words to consume
them when finished.

## HTTP static file server

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `py-http-serve-start` | `( directory host port -- server )` | Start a threaded static file server and return its server object. Port `0` asks the OS for an available port. |
| `py-http-serve-port` | `( server -- port )` | Return the actual bound port. |
| `py-http-serve-stop` | `( server -- )` | Stop the server and close its listening socket. |

The server supports the basic GET and HEAD behavior of Python's
`SimpleHTTPRequestHandler`. Choose `127.0.0.1` for access from the same
computer. To accept connections from other machines, bind to an appropriate
LAN address or `0.0.0.0` and use the machine's reachable address in the
client. The server has no authentication; anyone who can connect can read
files under the directory you provide. Do not serve a directory containing
private files.

In an interactive PyForth session, keep the returned server object on the
stack until you stop it:

```forth
"examples" "127.0.0.1" 8000 py-http-serve-start
dup py-http-serve-port . cr
\ In another terminal, request http://127.0.0.1:8000/README.md
py-http-serve-stop
```

## Serial ports

| Word | Stack effect | Behavior |
| --- | --- | --- |
| `py-serial-open` | `( port baud timeout -- serial )` | Open a serial port with a timeout in seconds. |
| `py-serial-close` | `( serial -- )` | Close the port. |
| `py-serial-write` | `( text serial -- bytes-written )` | Encode text as UTF-8 and write it. |
| `py-serial-read` | `( count serial -- bytes )` | Read up to `count` bytes. |
| `py-serial-read-text` | `( count serial -- text )` | Read up to `count` bytes and decode UTF-8, replacing invalid sequences. |

The serial object is an ordinary Python `serial.Serial` instance and can be
passed between these words. Use the device name for your platform, such as
`/dev/ttyUSB0` or `COM3`.

```forth
"/dev/ttyUSB0" 9600 1 py-serial-open
dup "hello\n" swap py-serial-write . cr
dup 64 swap py-serial-read-text type
py-serial-close
```

Serial behavior depends on the device, permissions and operating system. The
examples open real ports and make real network requests; load trusted files
and use only resources you intend to access.
