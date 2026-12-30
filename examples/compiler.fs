\ Compile a constant once, then use it in an ordinary definition.
: seconds-per-hour [ 60 60 * ] literal ;
: hours>seconds seconds-per-hour * ;
2 hours>seconds . cr

\ An immediate Forth word runs while its caller is being compiled.
: emit-pair 2 ['] literal execute ; immediate
: pair-size emit-pair ;
pair-size . cr

\ Register a primitive, then generate two calls to a named word.
py:
def cube():
    push(pop() ** 3)

def twice():
    name = vm.next_token()
    vm.compile_call(name)
    vm.compile_call(name)

vm.define("cube", cube)
vm.define_immediate("twice", twice)
;py
: ninth-power twice cube ;
2 ninth-power . cr
