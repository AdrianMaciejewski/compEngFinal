clear

i=1
for solution in ./tests/task*/*.bin; do
    testname=$(basename "$solution")
    printf "%3d) %-20.20s: " "$i" "$testname"

    # Run checker, capture its output (stdout+stderr), strip leading newlines so output starts on same column
    checker_output=$(python3 isa_sim.py "$solution" 2>&1)
    checker_output=$(printf "%s" "$checker_output" | sed ':a;N;$!ba;s/^\n*//')

    # Print checker output and newline
    printf "%s\n" "$checker_output"

    i=$((i+1))
done