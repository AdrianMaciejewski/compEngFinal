#Supported instruction: R-type: ADD, SUB, AND, OR, XOR, SLL, SRL, SRA, SLT, SLTU
#                    I-type: ADDI, ANDI, ORI, XORI, SLLI, SRLI, SRAI, SLTI, SLTIU
#                    Load: LW, LI
#                    Store: SW
#                    Branch: BEQ, BNE, BLT, BGE
#                    J-type: JAL

import sys, os

from utils import *

### Program counter
pc = 0
### Register File
registerfile = ["0"*32] * 32 # 32 registers of 32 bits each
### Data Memory
data_memory: list[str] = ["0"*8] * 2**20 # 1 MB of data memory, byte-addressable
### Instruction Memory
instruction_memory = ["0"*32] * 1024

def execute_store(funct3: str, address: int, rs2: int):
    global data_memory, registerfile
    # RISC-V stores are little-endian, because program memory is little-endian
    match funct3:
        case "000": #SB
            data_memory[address] = registerfile[rs2][24:32]
        case "001": #SH
            data_memory[address] = registerfile[rs2][24:32]
            data_memory[address+1] = registerfile[rs2][16:24]
        case "010": #SW
            data_memory[address] = registerfile[rs2][24:32]
            data_memory[address+1] = registerfile[rs2][16:24]
            data_memory[address+2] = registerfile[rs2][8:16]
            data_memory[address+3] = registerfile[rs2][0:8]
        case _:
            raise Exception(f"invalid opcode: func3 '{funct3}', line {pc}")
        

def execute_branch(funct3: str, rs1: int, rs2: int, imm: int) -> bool:
    """Execute branch instruction. Returns True if branch was taken, False otherwise."""
    global pc, registerfile
    
    rs1_val = twos_complement_to_int(registerfile[rs1])
    rs2_val = twos_complement_to_int(registerfile[rs2])
    match funct3:
        case "000": #BEQ
            if rs1_val == rs2_val:
                pc += (imm // 4)
                return True
        case "001": #BNE
            if rs1_val != rs2_val:
                pc += (imm // 4)
                return True
        case "100": #BLT
            if rs1_val < rs2_val:
                pc += (imm // 4)
                return True
        case "110": #BLTU
            if int(registerfile[rs1], 2) < int(registerfile[rs2], 2):
                pc += (imm // 4)
                return True
        case "101": #BGE
            if rs1_val >= rs2_val:
                pc += (imm // 4)
                return True
        case "111": #BGEU
            if int(registerfile[rs1], 2) >= int(registerfile[rs2], 2):
                pc += (imm // 4)
                return True
        case _:
            raise Exception(f"invalid opcode: func3 '{funct3}', line {pc}")
    return False


def execute_load_imm(funct3: str, address: int, rd: int):
    global data_memory, registerfile
    # RISC-V loads are little-endian, because program memory is little-endian
    match funct3:
        case "000": #LB
            registerfile[rd] = sign_extend(data_memory[address], 32)
        case "001": #LH
            registerfile[rd] = sign_extend(data_memory[address+1] + data_memory[address], 32)
        case "010": #LW
            registerfile[rd] = data_memory[address+3] + data_memory[address+2] + data_memory[address+1] + data_memory[address]
        case "100": #LBU
            registerfile[rd] = zero_extend(data_memory[address], 32)
        case "101": #LHU
            registerfile[rd] = zero_extend(data_memory[address+1] + data_memory[address], 32)
        case _:
            raise Exception(f"invalid opcode: func3 '{funct3}', line {pc}")

def derive_funct3_r(funct3: str, funct7: str) -> str:
    if funct3=="000":
        if funct7=="0000000":
            return "ADD"
        elif funct7=="0100000":
            return "SUB"
        else:
            raise Exception(f"invalid opcode: func7 '{funct7}', line {pc+1}")
    elif funct3=="100":
        return "XOR"
    elif funct3=="110":
        return "OR"
    elif funct3=="111":
        return "AND"
    elif funct3=="001":
        return "SLL"
    elif funct3=="101":
        if funct7=="0000000":
            return "SRL"
        elif funct7=="0100000":
            return "SRA"
        else:
            raise Exception(f"invalid opcode: func7 '{funct7}', line {pc+1}")
    elif funct3=="010":
        return "SLT"
    elif funct3=="011":
        return "SLTU"
    else:
        raise Exception(f"invalid opcode: func3 '{funct3}', line {pc+1}")

def derive_funct3_i(funct3: str, funct7: str) -> str:
    if funct3=="000":
        return "ADD"
    elif funct3=="100":
        return "XOR"
    elif funct3=="110":
        return "OR"
    elif funct3=="111":
        return "AND"
    elif funct3=="001":
        return "SLL"
    elif funct3=="101":
        if funct7=="0000000":
            return "SRL"
        elif funct7=="0100000":
            return "SRA"
        else:
            raise Exception(f"invalid opcode: func7 '{funct7}', line {pc}")
    elif funct3=="010":
        return "SLT"
    elif funct3=="011":
        return "SLTU"
    else:
        raise Exception(f"invalid opcode: func3 '{funct3}', line {pc}")

def decode_instruction(instruction: str) -> str:
    global pc, registerfile, rd
    was_jumped = False
    opcode = instruction[25:]
    if opcode=="0110011": #R-type
        # Decode
        funct7 = instruction[:7]
        rs2 = int(instruction[7:12], 2)
        rs1 = int(instruction[12:17], 2)
        funct3 = instruction[17:20]
        rd = int(instruction[20:25], 2)
        ALUOpcode = derive_funct3_r(funct3, funct7)
        
        # Execute    
        if rd != 0:
            result = ALU(ALUOpcode, twos_complement_to_int(registerfile[rs1]), twos_complement_to_int(registerfile[rs2]))
            registerfile[rd] = int_to_twos_complement(result, 32)
        

    elif opcode=="0010011": #I-type
        # Decode
        funct3 = instruction[17:20]
        rd = int(instruction[20:25], 2)
        rs1 = int(instruction[12:17], 2)
        funct7 = instruction[:7]
        ALUOpcode = derive_funct3_i(funct3, funct7)
        imm = twos_complement_to_int(instruction[:12])
        
        # Execute
        if rd != 0:
            result = ALU(ALUOpcode, twos_complement_to_int(registerfile[rs1]), imm)
            registerfile[rd] = int_to_twos_complement(result, 32)
    
    elif opcode=="0000011": #Load I-type
        # Decode
        funct3 = instruction[17:20]
        rd = int(instruction[20:25], 2)
        rs1 = int(instruction[12:17], 2)
        imm = twos_complement_to_int(instruction[:12])
        address = twos_complement_to_int(registerfile[rs1]) + imm
        
        # Execute
        execute_load_imm(funct3, address, rd)
    
    elif opcode=="0110111": #Load U-type (LUI)
        # Decode
        rd = int(instruction[20:25], 2)
        imm = twos_complement_to_int(instruction[:20])
        
        # Execute
        registerfile[rd] = int_to_twos_complement(imm << 12, 32)
    
    elif opcode=="0010111": # U-Type AUIPC
        # Decode
        rd = int(instruction[20:25], 2)
        imm = twos_complement_to_int(instruction[:20])
        
        # Execute
        registerfile[rd] =  int_to_twos_complement(pc * 4 + (imm << 12), 32)
    
    elif opcode=="0100011": #S-type
        # Decode
        funct3 = instruction[17:20]
        rs1 = int(instruction[12:17], 2)
        rs2 = int(instruction[7:12], 2)
        imm_4_0 = instruction[20:25]
        imm_11_5 = instruction[0:7]
        imm = twos_complement_to_int(imm_11_5 + imm_4_0)
        address =  twos_complement_to_int(registerfile[rs1]) + imm
        
        # Execute
        execute_store(funct3, address, rs2)
    
    elif opcode=="1100011": #B-type
        # Decode
        funct3 = instruction[17:20]
        rs1 = int(instruction[12:17], 2)
        rs2 = int(instruction[7:12], 2)
        imm_4_1 = instruction[20:24]
        imm_10_5 = instruction[1:7]
        imm_11 = instruction[24]
        imm_12 = instruction[0]
        imm = twos_complement_to_int(imm_12 + imm_11 + imm_10_5 + imm_4_1 + "0")
        
        # Execute
        was_jumped = execute_branch(funct3, rs1, rs2, imm)
        
    elif opcode=="1101111": #J-type (JAL)
        # Decode
        rd = int(instruction[20:25], 2)
        imm_19_12 = instruction[12:20]
        imm_11 = instruction[11]
        imm_10_1 = instruction[1:11]
        imm_20 = instruction[0]
        imm = twos_complement_to_int(imm_20 + imm_19_12 + imm_11 + imm_10_1 + "0")
        
        # Execute
        if rd != 0:
            registerfile[rd] = int_to_twos_complement((pc + 1) * 4, 32) # store return address
        pc += imm // 4 # jump
        
        was_jumped = True
        
    elif opcode=="1100111": #JALR
        # Decode
        rd = int(instruction[20:25], 2)
        rs1 = int(instruction[12:17], 2)
        imm = twos_complement_to_int(instruction[:12])
        
        # Execute
        if rd != 0:
            registerfile[rd] = int_to_twos_complement((pc + 1) * 4, 32) # store return address
        pc = (twos_complement_to_int(registerfile[rs1]) + imm) // 4
        was_jumped = True        
        
    elif opcode=="1110011": #ECALL
        if twos_complement_to_int(registerfile[17])==10: #a7==10
            print("Program exited with ecall")
            return False, False

    else:
        raise Exception(f"invalid opcode '{opcode}' in line {pc}")
    return True, was_jumped
    
def ALU(opc: str, a: int, b: int) -> int:
    if opc=="ADD":
        return a+b
    elif opc=="SUB":
        return a-b
    elif opc=="XOR":
        return a^b
    elif opc=="OR":
        return a|b
    elif opc=="AND":
        return a&b
    elif opc=="SLL":
        return a<<(b & 0x1F) # only the lower 5 bits are used for the shift amount
    elif opc=="SRL":
        return (a % 0x100000000) >> (b & 0x1F) # only the lower 5 bits are used for the shift amount
    elif opc=="SRA":
        return a >> (b & 0x1F) # only the lower 5 bits are used for the shift amount
    elif opc=="SLT":
        return 1 if a<b else 0
    elif opc=="SLTU":
        return 1 if (a%0x100000000)<(b%0x100000000) else 0
    else:
        raise Exception(f"invalid ALU opcode '{opc}' in line {pc}")


def load_instruction_memory(path: str, instruction_memory: list):        
    with open(path, "rb") as file:
        data = file.read()
    
    # Assuming each instruction is 4 bytes (32 bits)
    for i in range(0, min(len(data) // 4, 1024)):
        word = data[i*4:(i+1)*4]
        instruction_memory[i] = format(int.from_bytes(word, byteorder='little'), '032b')

def bytes_to_bin_string(b):
    return ''.join(f'{byte:08b}' for byte in b)

def copy_instruction_memory_to_data_memory(instruction_memory, data_memory):
    """Copy instruction memory to data memory - a.k.a. the program is loaded into data memory"""
    for i in range(len(instruction_memory)):
        instruction = instruction_memory[i]
        
        # Store instruction in data memory (little-endian)
        data_memory[i*4] = instruction[24:32]
        data_memory[i*4 + 1] = instruction[16:24]
        data_memory[i*4 + 2] = instruction[8:16]
        data_memory[i*4 + 3] = instruction[0:8]

def write_results(test_name: str):    
    with open("tests/results/"+test_name+".res", "wb") as file:
        for i in range(len(registerfile)):
            reg = registerfile[i]
            file.write(twos_complement_to_int(reg).to_bytes(4, byteorder='little', signed=True))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: isa_sim.py <binary_input_file>")
        sys.exit(1)

    input_path = sys.argv[1]
    load_instruction_memory(input_path, instruction_memory)
    copy_instruction_memory_to_data_memory(instruction_memory, data_memory)
    
    is_running = True
    while is_running:
        instruction = instruction_memory[pc]
        is_running, was_jumped = decode_instruction(instruction)
        if not was_jumped:
            pc += 1
    
    test_name = os.path.splitext(os.path.basename(input_path))[0]
    write_results(test_name)