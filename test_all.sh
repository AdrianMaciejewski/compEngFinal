# ...existing code...
#!/bin/sh

# Run all .res tests found under tests/task* and compare them to tests/results
clear

i=1
for solution in ./tests/task*/*.res; do
    [ -e "$solution" ] || continue
    testname=$(basename "$solution")
    expected="./tests/results/$testname"

    # If expected missing print aligned missing message and continue
    if [ ! -e "$expected" ]; then
        printf "%3d) %-20.20s: MISSING expected %s\n" "$i" "$testname" "$expected" >&2
        i=$((i+1))
        continue
    fi

    # Print index and testname left-justified in a fixed-width field (20 chars) without newline
    printf "%3d) %-20.20s: " "$i" "$testname"

    # Run checker, capture its output (stdout+stderr), strip leading newlines so output starts on same column
    checker_output=$(./test_final_proj/02155_check_output.sh "$solution" "$expected" 2>&1)
    checker_output=$(printf "%s" "$checker_output" | sed ':a;N;$!ba;s/^\n*//')

    # Print checker output and newline
    printf "%s\n" "$checker_output"

    i=$((i+1))
done
# ...existing code...