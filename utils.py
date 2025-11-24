def int_to_twos_complement(value, bits):
    """Convert a signed integer to a two's complement binary string of length bits."""
    if value < 0:
        value = (1 << bits) + value   # add 2^bits
    
    return format(value & ((1 << bits) - 1), f"0{bits}b")

def twos_complement_to_int(b):
    """Convert a two's complement binary string to a signed integer."""
    n = len(b)              # number of bits
    value = int(b, 2)       # interpret as unsigned first
    
    if value & (1 << (n - 1)):   # if MSB = 1 → negative number
        value -= 1 << n          # subtract 2^n
    
    return value

def sign_extend(b: str, new_bits: int) -> str:
    """
    Sign-extend a two's complement binary string 'b' to 'new_bits' bits.
    Returns a binary string.
    """
    sign = b[0]  # '0' or '1'
    extension = sign * (new_bits - len(b))
    return extension + b

def zero_extend(b: str, new_bits: int) -> str:
    """
    Zero-extend a binary string 'b' to 'new_bits' bits.
    Returns a binary string.
    """
    extension = "0" * (new_bits - len(b))
    return extension + b
