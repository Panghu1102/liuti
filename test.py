import serial
import time

ser = serial.Serial("COM4", 9600, timeout=3)

print("串口连接成功，等待数据...")

while True:
    data = ser.readline()
    if data:
        print("收到数据：", data.decode("utf-8", errors="replace").strip())
    else:
        print("读取超时，暂未收到数据")

    time.sleep(0.1)