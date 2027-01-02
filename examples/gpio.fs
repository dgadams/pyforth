\ Raspberry Pi GPIO helpers for PyForth.
\ Load on a Raspberry Pi with: "examples/gpio.fs" require
\ Uses BCM pin numbering through the RPi.GPIO package.

py: gpio-out ( bcm-pin initial-state -- )
    import RPi.GPIO as GPIO
    initial = int(pop())
    pin = int(pop())
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(pin, GPIO.OUT, initial=GPIO.HIGH if initial else GPIO.LOW)
;py

py: gpio-in ( bcm-pin -- )
    import RPi.GPIO as GPIO
    pin = int(pop())
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(pin, GPIO.IN)
;py

py: gpio-high ( bcm-pin -- )
    import RPi.GPIO as GPIO
    GPIO.output(int(pop()), GPIO.HIGH)
;py

py: gpio-low ( bcm-pin -- )
    import RPi.GPIO as GPIO
    GPIO.output(int(pop()), GPIO.LOW)
;py

py: gpio-read ( bcm-pin -- value )
    import RPi.GPIO as GPIO
    push(GPIO.input(int(pop())))
;py

py: gpio-cleanup-pin ( bcm-pin -- )
    import RPi.GPIO as GPIO
    GPIO.cleanup(int(pop()))
;py

py: gpio-cleanup ( -- )
    import RPi.GPIO as GPIO
    GPIO.cleanup()
;py
