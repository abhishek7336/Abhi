#define MOTOR_IN1 8
#define MOTOR_IN2 9

String command = "";


void setup()
{

Serial.begin(9600);


pinMode(
MOTOR_IN1,
OUTPUT
);


pinMode(
MOTOR_IN2,
OUTPUT
);


stopVehicle();


Serial.println(
"ATmega Ready"
);

}



void loop()
{


if(
Serial.available()
)
{

command =
Serial.readStringUntil('\n');


command.trim();



Serial.print(
"Received: "
);


Serial.println(
command
);



if(
command=="START"
)
{


startVehicle();


}



else if(
command=="STOP"
||
command=="BLOCK"
)
{


stopVehicle();


}


}


}





void startVehicle()
{

digitalWrite(
MOTOR_IN1,
HIGH
);


digitalWrite(
MOTOR_IN2,
LOW
);


Serial.println(
"Ignition Started"
);

}





void stopVehicle()
{

digitalWrite(
MOTOR_IN1,
LOW
);


digitalWrite(
MOTOR_IN2,
LOW
);


Serial.println(
"Ignition Blocked"
);

}