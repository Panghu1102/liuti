// 由 Panghu1102（Li Xinze）完成！
#include <Wire.h>
#include <Adafruit_ADS1X15.h>

// ===== 串口与采样参数 =====
const int BAUD_RATE = 9600;             // 波特率，须与 Python 端一致
const int SAMPLE_DELAY_MS = 50;         // 采样间隔，毫秒
const int VOLT_DECIMALS = 5;            // 发送电压保留小数位

// ===== ADS1115 参数 =====
const int ADS1115_CHANNEL = 0;          // 使用 A0 通道
const adsGain_t ADS1115_GAIN = GAIN_TWOTHIRDS;  // ±6.144V 量程，覆盖 0-5V 输入

Adafruit_ADS1115 ads;                   // 默认 I2C 地址 0x48

void setup() {
  Serial.begin(BAUD_RATE);              // 初始化串口
  ads.begin();                          // 初始化 ADS1115（默认 0x48）
  ads.setGain(ADS1115_GAIN);            // 设置量程
}

void loop() {
  int16_t adc = ads.readADC_SingleEnded(ADS1115_CHANNEL);  // 读 16 位原始值
  float volt = ads.computeVolts(adc);   // 按当前增益自动换算成电压
  Serial.println(volt, VOLT_DECIMALS);  // 发送给电脑
  delay(SAMPLE_DELAY_MS);
}