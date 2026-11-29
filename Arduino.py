import time
import serial
import math

# ===== 串口参数 =====
SERIAL_PORT = "/dev/ttyUSB0"   # 串口号，Windows 改成 "COM3" 等，设备管理器里查看
BAUD_RATE = 9600               # 波特率，必须与 Arduino 程序里一致
TIMEOUT = 1                    # 串口读取超时时间，单位秒
READ_INTERVAL = 0.05           # 每次循环后的等待时间，单位秒

# ===== 物理与装置参数 =====
RHO = 1000.0                   # 水的密度，纯水约 1000 kg/m³
A_JET = 0.02                   # 水流横截面积，单位 m²，按你的水槽实际测量填写
ETA = 1.0                      # 拦截系数，连续全拦截取 1，单片旋转需标定填写
ALPHA_DEG = 30.0               # 板面与水流方向的夹角，单位度，你用的是 30 或 37
V1 = 2.0                       # 履带或叶片的切向速度，单位 m/s

# ===== 传感器标定参数（用砝码标定得到） =====
K = 200.0                      # 电压转力的斜率，单位 N/V
V0 = 0.05                      # 零力时的电压偏置，单位 V

# ===== 显示格式 =====
VOLT_DECIMALS = 4              # 电压保留小数位
FORCE_DECIMALS = 2             # 力保留小数位
SPEED_DECIMALS = 3             # 水速保留小数位

def calc_v0(fx, v1, alpha_rad, a_jet, rho, eta):
    return fx / (eta * rho * a_jet * v1 * math.cos(alpha_rad) ** 2)

def voltage_to_force(v, k, v0):
    return k * max(v - v0, 0.0)

alpha_rad = math.radians(ALPHA_DEG)

ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)

try:
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if line:
            try:
                v = float(line)
                fx = voltage_to_force(v, K, V0)
                v0_result = calc_v0(fx, V1, alpha_rad, A_JET, RHO, ETA)
                print(f"V={v:.{VOLT_DECIMALS}f} -> Fx={fx:.{FORCE_DECIMALS}f}N -> v0={v0_result:.{SPEED_DECIMALS}f}m/s")
            except ValueError:
                pass
        time.sleep(READ_INTERVAL)
except KeyboardInterrupt:
    ser.close()