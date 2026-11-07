# AWS Setup

## Prerequisites

- AWS account with CLI configured (`aws configure`)
- Region: us-east-1 (required for Alexa Smart Home skills)

## 1. Create Lambda Function

```bash
cd lambda/

# Package the function
zip -r ../lambda.zip . ../config/devices.json

# Create IAM role
aws iam create-role \
  --role-name alexa-tv-lambda-role \
  --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'

# Attach policies
aws iam attach-role-policy --role-name alexa-tv-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam attach-role-policy --role-name alexa-tv-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/AWSIoTDataAccess

# Create function
aws lambda create-function \
  --function-name alexa-tv-control \
  --runtime python3.12 \
  --handler lambda_function.lambda_handler \
  --role arn:aws:iam::<ACCOUNT_ID>:role/alexa-tv-lambda-role \
  --zip-file fileb://../lambda.zip \
  --timeout 10

# Add Alexa trigger permission
aws lambda add-permission \
  --function-name alexa-tv-control \
  --statement-id alexa-smart-home \
  --action lambda:InvokeFunction \
  --principal alexa-connectedhome.amazon.com \
  --event-source-token amzn1.ask.skill.<SKILL_ID>
```

## 2. Set Up AWS IoT Core

```bash
# Create IoT thing for the bridge
aws iot create-thing --thing-name mango-bridge

# Create certificates
aws iot create-keys-and-certificate \
  --set-as-active \
  --certificate-pem-outfile certs/client.crt \
  --private-key-outfile certs/client.key \
  --public-key-outfile certs/client.pub

# Download root CA
curl -o certs/AmazonRootCA1.pem https://www.amazontrust.com/repository/AmazonRootCA1.pem

# Create and attach IoT policy
aws iot create-policy --policy-name mango-bridge-policy \
  --policy-document '{
    "Version":"2012-10-17",
    "Statement":[{
      "Effect":"Allow",
      "Action":["iot:Connect","iot:Subscribe","iot:Receive"],
      "Resource":"*"
    }]
  }'

# Attach policy and thing to certificate (use cert ARN from create output)
aws iot attach-policy --policy-name mango-bridge-policy --target <CERT_ARN>
aws iot attach-thing-principal --thing-name mango-bridge --principal <CERT_ARN>

# Get endpoint for bridge.conf
aws iot describe-endpoint --endpoint-type iot:Data-ATS
```

## 3. Set Lambda Environment Variables

```bash
IOT_ENDPOINT=$(aws iot describe-endpoint --endpoint-type iot:Data-ATS --query 'endpointAddress' --output text)

aws lambda update-function-configuration \
  --function-name alexa-tv-control \
  --environment "Variables={IOT_ENDPOINT=$IOT_ENDPOINT,MQTT_TOPIC_PREFIX=alexa-tv-control}"
```
