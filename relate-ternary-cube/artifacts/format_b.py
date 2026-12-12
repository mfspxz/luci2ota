def run(value):
    # Independent implementation of the same contract (no f-string).
    sign = "-" if value < 0 else ""
    return "total=" + sign + str(abs(value))
