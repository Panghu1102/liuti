import time
import serial
import math

SERIAL_PORT = "COM3"      # 你的板子端口，之前菜单里显示的就是 COM3
BAUD_RATE = 9600          # 与 Arduino 代码里的 BAUD_RATE 一致
TIMEOUT = 1               # 读取超时，秒
READ_INTERVAL = 0.05      # 每次循环间隔，秒

RHO = 1000.0              # 水密度 kg/m³
A_JET = 0.02              # 水流横截面积 m²，按实际改
ETA = 1.0                 # 拦截系数，单片旋转需标定
ALPHA_DEG = 30.0          # 板面与水流夹角
V1 = 2.0                  # 履带/叶片切向速度 m/s

K = 12.0                  # 电压转力斜率 N/V，砝码标定后改
V0 = 0.05                 # 零力电压偏置 V，标定后改

def voltage_to_force(v, k, v0):
    return k * max(v - v0, 0.0)

def calc_v0(fx, v1, alpha_rad, a_jet, rho, eta):
    return fx / (eta * rho * a_jet * v1 * math.cos(alpha_rad) ** 2)

alpha_rad = math.radians(ALPHA_DEG)

ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)
print("串口已打开，开始读取...")

try:
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if line:
            try:
                v = float(line)
                fx = voltage_to_force(v, K, V0)
                v0_result = calc_v0(fx, V1, alpha_rad, A_JET, RHO, ETA)
                print(f"V={v:.4f}V -> Fx={fx:.2f}N -> v0={v0_result:.3f}m/s")
            except ValueError:
                pass
        time.sleep(READ_INTERVAL)
except KeyboardInterrupt:
    ser.close()
    print("已停止")