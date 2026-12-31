py: square
    n = pop()
    push(n * n)
;py
2 constant scale-factor
: sum-squares square swap square + ;
: scaled-sum sum-squares scale-factor * ;
3 4 sum-squares . cr
3 4 scaled-sum . cr
