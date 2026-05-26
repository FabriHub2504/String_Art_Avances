#include <Servo.h>
#include <avr/pgmspace.h>

// ================= NEMA17 =================
#define STEP_N17 6
#define DIR_N17  7
#define EN_N17   8
#define LIMIT_1  A0

const int VEL_N17_US = 150;
const long PASOS_10CM = 30000;

// ================= NEMA23 / DM556 =================
#define PUL_DM556 9
#define DIR_DM556 10

const int PUNTOS_LIENZO = 120;
const int PULSOS_MOTOR_REV = 8000;
const float RELACION_REDUCTOR = 5.0;

const int VEL_DM556_US = 25;

// ================= SERVO =================
#define SERVO_PIN A3

Servo boquilla;

const int SERVO_ARRIBA = 0;
const int SERVO_ABAJO  = 165;

// ================= SECUENCIA DEFINITIVA =================
// Pega aquí tus puntos definitivos.
// Deben estar entre 0 y 255. Como tienes 120 puntos, byte sirve perfecto.
const byte puntos[] PROGMEM = {
  0, 45, 48, 93, 96, 141, 144, 189, 192, 237, 240
};
// =========================================================

const int N = sizeof(puntos) / sizeof(puntos[0]);

long pasosPorPunto;
int puntoActual = 0;
bool listoParaHilar = false;

void setup() {
  Serial.begin(9600);

  pinMode(STEP_N17, OUTPUT);
  pinMode(DIR_N17, OUTPUT);
  pinMode(EN_N17, OUTPUT);
  pinMode(LIMIT_1, INPUT_PULLUP);

  pinMode(PUL_DM556, OUTPUT);
  pinMode(DIR_DM556, OUTPUT);

  boquilla.attach(SERVO_PIN);
  boquilla.write(SERVO_ARRIBA);

  pasosPorPunto = (PULSOS_MOTOR_REV * RELACION_REDUCTOR) / PUNTOS_LIENZO;

  Serial.println(F("Iniciando homing del NEMA17..."));

  homingNema17();

  Serial.println(F("Homing terminado."));
  Serial.println(F("Escribe ok para comenzar el hilado."));
}

void loop() {
  if (!listoParaHilar && Serial.available()) {
    String comando = Serial.readStringUntil('\n');
    comando.trim();

    if (comando == "ok" || comando == "OK") {
      listoParaHilar = true;

      Serial.println(F("Comenzando hilado..."));

      puntoActual = pgm_read_byte(&puntos[0]);

      ejecutarSecuencia();

      boquilla.write(SERVO_ARRIBA);
      Serial.println(F("Hilado terminado."));

      while (true);
    }
  }
}

// ================= NEMA17 HOMING =================

void homingNema17() {
  digitalWrite(EN_N17, LOW);

  // Retrocede
  digitalWrite(DIR_N17, HIGH);

  // Según tu prueba funcional:
  // retrocede mientras NO esté presionado.
  while (digitalRead(LIMIT_1) != LOW) {
    darPasoN17();
  }

  // Ya tocó el fin de carrera
  digitalWrite(EN_N17, HIGH);
  delay(1000);

  // Avanza
  digitalWrite(EN_N17, LOW);
  digitalWrite(DIR_N17, LOW);

  moverNema17(PASOS_10CM);

  digitalWrite(EN_N17, HIGH);
}

void darPasoN17() {
  digitalWrite(STEP_N17, HIGH);
  delayMicroseconds(VEL_N17_US);
  digitalWrite(STEP_N17, LOW);
  delayMicroseconds(VEL_N17_US);
}

void moverNema17(long pasos) {
  for (long i = 0; i < pasos; i++) {
    darPasoN17();
  }
}

// ================= HILADO =================

void ejecutarSecuencia() {
  for (int i = 1; i < N; i++) {
    int destino = pgm_read_byte(&puntos[i]);

    moverLienzoAlPunto(destino);

    if (i % 2 == 1) {
      boquilla.write(SERVO_ABAJO);
    } else {
      boquilla.write(SERVO_ARRIBA);
    }

    delay(700);
  }
}

void moverLienzoAlPunto(int destino) {
  int delta = destino - puntoActual;

  if (delta < 0) {
    digitalWrite(DIR_DM556, LOW);
    delta = -delta;
  } else {
    digitalWrite(DIR_DM556, HIGH);
  }

  long pasos = delta * pasosPorPunto;

  for (long i = 0; i < pasos; i++) {
    digitalWrite(PUL_DM556, HIGH);
    delayMicroseconds(VEL_DM556_US);
    digitalWrite(PUL_DM556, LOW);
    delayMicroseconds(VEL_DM556_US);
  }

  puntoActual = destino;
}