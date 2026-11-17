# AWS Setup

## Prerequisites

- AWS CLI installed and configured (`aws configure`)
- Region: eu-west-1 (for India; use us-east-1 for North America)
- Fill in `config/aws.conf` with your AWS Account ID and profile name

### Required IAM Permissions

The CLI user/role needs these permissions:

```
iam:CreateRole, iam:AttachRolePolicy, iam:PassRole
lambda:CreateFunction, lambda:AddPermission, lambda:UpdateFunctionConfiguration
iot:CreateThing, iot:CreateKeysAndCertificate, iot:CreatePolicy,
iot:AttachPolicy, iot:AttachThingPrincipal, iot:DescribeEndpoint
```

If using a restricted IAM user, create a policy with these permissions.
Admin access works too but is not required.

### Switching AWS Accounts

To move everything to a different AWS account later:
1. Update `config/aws.conf` with the new account ID and profile
2. Re-run the setup steps below — all resource names are configurable in `aws.conf`
3. Update the Lambda ARN in the Alexa Developer Console
4. Re-generate IoT certificates and copy to the Mango

## 0. Load Config

All commands below use variables from `config/aws.conf`. Source it first:

```bash
source config/aws.conf
export AWS_PROFILE AWS_REGION
```

## 1. Create Lambda Function

```bash
cd lambda/

# Package the function
zip -r ../lambda.zip . ../config/devices.json

# Create IAM role
aws iam create-role \
  --role-name "$LAMBDA_ROLE_NAME" \
  --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'

# Attach policies
aws iam attach-role-policy --role-name "$LAMBDA_ROLE_NAME" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam attach-role-policy --role-name "$LAMBDA_ROLE_NAME" \
  --policy-arn arn:aws:iam::aws:policy/AWSIoTDataAccess

# Create function
aws lambda create-function \
  --function-name "$LAMBDA_FUNCTION_NAME" \
  --runtime python3.12 \
  --handler lambda_function.lambda_handler \
  --role "arn:aws:iam::${AWS_ACCOUNT_ID}:role/${LAMBDA_ROLE_NAME}" \
  --zip-file fileb://../lambda.zip \
  --timeout 10

# Add Alexa trigger permission
aws lambda add-permission \
  --function-name "$LAMBDA_FUNCTION_NAME" \
  --statement-id alexa-smart-home \
  --action lambda:InvokeFunction \
  --principal alexa-connectedhome.amazon.com \
  --event-source-token "$ALEXA_SKILL_ID"
```

## 2. Set Up AWS IoT Core

```bash
# Create IoT thing for the bridge
aws iot create-thing --thing-name "$IOT_THING_NAME"

# Create certificates
aws iot create-keys-and-certificate \
  --set-as-active \
  --certificate-pem-outfile certs/client.crt \
  --private-key-outfile certs/client.key \
  --public-key-outfile certs/client.pub

# Download root CA
curl -o certs/AmazonRootCA1.pem https://www.amazontrust.com/repository/AmazonRootCA1.pem

# Create and attach IoT policy
aws iot create-policy --policy-name "$IOT_POLICY_NAME" \
  --policy-document '{
    "Version":"2012-10-17",
    "Statement":[{
      "Effect":"Allow",
      "Action":["iot:Connect","iot:Subscribe","iot:Receive"],
      "Resource":"*"
    }]
  }'

# Attach policy and thing to certificate (use cert ARN from create output)
aws iot attach-policy --policy-name "$IOT_POLICY_NAME" --target <CERT_ARN>
aws iot attach-thing-principal --thing-name "$IOT_THING_NAME" --principal <CERT_ARN>

# Get endpoint for bridge.conf
aws iot describe-endpoint --endpoint-type iot:Data-ATS
```

## 3. Set Lambda Environment Variables

```bash
IOT_ENDPOINT=$(aws iot describe-endpoint --endpoint-type iot:Data-ATS --query 'endpointAddress' --output text)

aws lambda update-function-configuration \
  --function-name "$LAMBDA_FUNCTION_NAME" \
  --environment "Variables={IOT_ENDPOINT=$IOT_ENDPOINT,MQTT_TOPIC_PREFIX=alexa-tv-control}"
```

## 4. Verify

```bash
# Test Lambda with a discovery request
aws lambda invoke \
  --function-name "$LAMBDA_FUNCTION_NAME" \
  --region "$AWS_REGION" \
  --payload '{"directive":{"header":{"namespace":"Alexa.Discovery","name":"Discover","payloadVersion":"3","messageId":"test-123"},"payload":{"scope":{"type":"BearerToken","token":"test"}}}}' \
  --cli-binary-format raw-in-base64-out \
  /tmp/lambda-output.json && cat /tmp/lambda-output.json | python3 -m json.tool

# Check CloudWatch logs after Alexa invocation
aws logs describe-log-streams \
  --log-group-name "/aws/lambda/$LAMBDA_FUNCTION_NAME" \
  --order-by LastEventTime --descending --limit 1 \
  --region "$AWS_REGION"
```

## IAM Permissions for CLI User

The following managed policies are needed on the IAM user running these commands:
- `IAMFullAccess`
- `AWSLambda_FullAccess`
- `AWSIoTFullAccess`

These can be reduced to a custom policy after setup is complete.
