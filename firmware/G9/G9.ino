#include <Arduino.h>
// Grupo 9. Projeto direto. Transcricao do firmware de 24/12. Arduino-ESP32 3.x.
const double COEF_A1=0.701318, COEF_B0=2112.4691, COEF_B1=-1989.4485;
double e_k=0,e_k1=0,u_k=0,u_k1=0;
hw_timer_t *timer=nullptr;
volatile bool timer_tick=false;
bool novo_erro=false;
unsigned long t_anterior=0;
void IRAM_ATTR onTimer(){timer_tick=true;}
void setup(){
  Serial.begin(115200);
  Serial.setTimeout(5);
  timer=timerBegin(1000000);
  timerAttachInterrupt(timer,&onTimer);
  timerAlarm(timer,10000,true,0);
}
void loop(){
  if(Serial.available()){
    String linha=Serial.readStringUntil('\n');
    linha.trim();
    if(linha=="R"){
      e_k=e_k1=u_k=u_k1=0;
      novo_erro=false;
      timerRestart(timer);
      timer_tick=false;
      t_anterior=micros();
      Serial.println("OK");
    }else if(linha.length()){
      e_k=linha.toDouble();
      novo_erro=true;
    }
  }
  if(timer_tick && novo_erro){
    timer_tick=false;
    novo_erro=false;
    unsigned long agora=micros();
    u_k=COEF_A1*u_k1+COEF_B0*e_k+COEF_B1*e_k1;
    Serial.print(u_k,6);
    Serial.print(',');
    Serial.println(agora-t_anterior);
    t_anterior=agora;
    u_k1=u_k;
    e_k1=e_k;
  }
}

