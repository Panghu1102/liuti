// 由 Panghu1102（Li Xinze）完成！
const int BAUD_RATE = 9600;      // 波特率
const int FSR_PIN = A0;          // 传感器 OUT 接的引脚
const float VCC = 5.0;           // 供电电压 V
const int ADC_MAX = 1023;        // 10 位 ADC 最大值
const int SAMPLE_DELAY_MS = 50;  // 采样间隔 ms
const int VOLT_DECIMALS = 4;     // 电压小数位

void setup() {
  Serial.begin(BAUD_RATE);
}

void loop() {
  int adc = analogRead(FSR_PIN);               // 读 10 位原始值
  float volt = adc * (VCC / ADC_MAX);          // 换算电压
  Serial.println(volt, VOLT_DECIMALS);         // 发送
  delay(SAMPLE_DELAY_MS);
}