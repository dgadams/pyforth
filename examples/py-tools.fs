\ Small Python standard-library helpers for PyForth.
\ Load this file with: "examples/py-tools.fs" require
\ HTTP words make network requests. Serial words need optional pyserial.
\ Python blocks run with the interpreter's privileges. Load trusted files only.

py: py-json-parse ( text -- object )
    import json
    push(json.loads(pop()))
;py

py: py-json-format ( object -- text )
    import json
    push(json.dumps(pop(), ensure_ascii=False, indent=2))
;py

py: py-counter ( iterable -- counts )
    from collections import Counter
    push(dict(Counter(pop())))
;py

py: py-mean ( numbers -- number )
    import statistics
    push(statistics.mean(pop()))
;py

py: py-median ( numbers -- number )
    import statistics
    push(statistics.median(pop()))
;py

py: py-path-name ( path -- name )
    from pathlib import Path
    push(Path(pop()).name)
;py

py: py-path-parent ( path -- parent )
    from pathlib import Path
    push(str(Path(pop()).parent))
;py

py: py-path-suffix ( path -- suffix )
    from pathlib import Path
    push(Path(pop()).suffix)
;py

py: py-path-exists? ( path -- flag )
    from pathlib import Path
    push(Path(pop()).exists())
;py

\ The timeout is in seconds. HTTP errors and connection failures are raised.
\ Stack effects are ( url timeout -- status body ) and
\ ( url timeout -- status object ) for the JSON variant.
py: py-http-get ( url timeout -- status body )
    from urllib.request import urlopen
    timeout = float(pop())
    url = pop()
    with urlopen(url, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or 'utf-8'
        body = response.read().decode(charset, errors='replace')
        push(response.status)
        push(body)
;py

py: py-http-json ( url timeout -- status object )
    import json
    from urllib.request import urlopen
    timeout = float(pop())
    url = pop()
    with urlopen(url, timeout=timeout) as response:
        body = response.read()
        push(response.status)
        push(json.loads(body))
;py

\ Bind to the supplied host; port 0 selects an open port.
py: py-http-serve-start ( directory host port -- server )
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    port = int(pop())
    host = str(pop())
    directory = str(pop())
    handler = partial(SimpleHTTPRequestHandler, directory=directory)
    server = ThreadingHTTPServer((host, port), handler)
    Thread(target=server.serve_forever, daemon=True).start()
    push(server)
;py

py: py-http-serve-port ( server -- port )
    server = pop()
    push(server.server_address[1])
;py

py: py-http-serve-stop ( server -- )
    server = pop()
    server.shutdown()
    server.server_close()
;py

\ Install optional serial support with: python3 -m pip install pyserial
\ Open returns the serial object to the Forth stack for use by the other words.
py: py-serial-open ( port baud timeout -- serial )
    import serial
    timeout = float(pop())
    baud = int(pop())
    port = pop()
    push(serial.Serial(port=port, baudrate=baud, timeout=timeout))
;py

py: py-serial-close ( serial -- )
    device = pop()
    device.close()
;py

py: py-serial-write ( text serial -- bytes-written )
    device = pop()
    text = pop()
    push(device.write(str(text).encode('utf-8')))
;py

py: py-serial-read ( count serial -- bytes )
    device = pop()
    count = int(pop())
    push(device.read(count))
;py

py: py-serial-read-text ( count serial -- text )
    device = pop()
    count = int(pop())
    push(device.read(count).decode('utf-8', errors='replace'))
;py
