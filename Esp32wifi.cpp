#include <WiFi.h>
#include <PubSubClient.h>


// ---------------- WIFI ----------------

const char* ssid = "YOUR_WIFI_NAME";
const char* password = "YOUR_WIFI_PASSWORD";


// ---------------- MQTT ----------------

const char* mqtt_server = "broker.emqx.io";

const char* topic = "safestart/auth";


WiFiClient espClient;

PubSubClient client(espClient);


// MQ3 analog pin

#define MQ3_PIN 34


// Alcohol limit
int alcoholLimit = 1500;


bool authorized = false;



// MQTT message receive

void callback(
char* topic,
byte* payload,
unsigned int length
)
{

String msg="";


for(int i=0;i<length;i++)
{

msg += (char)payload[i];

}


Serial.print(
"MQTT Received: "
);

Serial.println(msg);



if(msg=="AUTHORIZED")
{

authorized=true;

Serial.println(
"Checking Alcohol..."
);

}

else
{

authorized=false;

Serial.println(
"BLOCK"
);

}

}





void setup()
{

Serial.begin(9600);


pinMode(
MQ3_PIN,
INPUT
);


// WIFI

WiFi.begin(
ssid,
password
);


while(
WiFi.status()!=WL_CONNECTED
)
{

delay(500);

Serial.println(
"Connecting WiFi"
);

}


Serial.println(
"WiFi Connected"
);


// MQTT

client.setServer(
mqtt_server,
1883
);


client.setCallback(
callback
);


while(
!client.connected()
)
{

client.connect(
"SafeStartESP32"
);

}


client.subscribe(
topic
);


Serial.println(
"MQTT Connected"
);

}





void loop()
{

client.loop();



if(authorized==true)
{


int alcoholValue = analogRead(
MQ3_PIN
);


Serial.print(
"Alcohol Level: "
);


Serial.println(
alcoholValue
);



if(
alcoholValue < alcoholLimit
)
{

Serial.println(
"START"
);

}


else
{

Serial.println(
"ALCOHOL DETECTED"
);


Serial.println(
"STOP"
);

}


delay(2000);

}

}