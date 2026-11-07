# Alexa Skill Setup

## 1. Create Skill

1. Go to [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask)
2. **Create Skill** → Name: "TV Control" → Type: **Smart Home** → Click Create
3. Note the **Skill ID** (needed for Lambda permission)

## 2. Configure Skill

1. In the skill config, set **Default endpoint** to your Lambda ARN:
   `arn:aws:lambda:us-east-1:<ACCOUNT_ID>:function:alexa-tv-control`
2. **Account Linking** is not required for dev/personal use

## 3. Enable Testing

1. Go to **Test** tab → Enable skill testing in **Development** mode
2. This makes the skill available only on your Alexa account

## 4. Discover Devices

Say: **"Alexa, discover my devices"**

Expected result: Alexa finds "Living Room TV" and "Bedroom TV"

## 5. Test Commands

| Say | Expected |
|-----|----------|
| "Alexa, turn on Living Room TV" | TV powers on |
| "Alexa, turn off Bedroom TV" | TV powers off |
| "Alexa, volume up on Living Room TV" | Volume increases |
| "Alexa, mute Bedroom TV" | TV mutes |
| "Alexa, switch to HDMI 1 on Living Room TV" | Input changes |
| "Alexa, open YouTube on Living Room TV" | YouTube launches |
| "Alexa, channel up on Bedroom TV" | Channel changes |

## No Certification Needed

For personal use, keep the skill in **Development** mode. It works indefinitely on your account without publishing or certification.
