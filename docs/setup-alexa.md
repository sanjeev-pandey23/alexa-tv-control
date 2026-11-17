# Alexa Skill Setup

## 1. Create Skill

1. Go to [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask)
2. **Create Skill** → Name: "TV Control" → Type: **Smart Home** → Model: **Smart Home** → Hosting: **Provision your own**
3. Note the **Skill ID** (starts with `amzn1.ask.skill.`)

## 2. Add Language/Locale

1. Go to **Build** → **Language Settings**
2. Add **English (IN)** — must match your Echo device's marketplace
3. You can keep English (US) as well, but EN-IN is required for India

## 3. Configure Endpoint

1. Go to **Build** → **Smart Home**
2. Set **Payload version**: v3
3. Set **Default endpoint**: `arn:aws:lambda:eu-west-1:<ACCOUNT_ID>:function:alexa-tv-control`
4. Check **Europe, India** and set the same ARN
5. **Save** — this will fail if the Lambda function doesn't exist yet (create it first via setup-aws.md)

## 4. Account Linking (Required)

Smart Home skills require account linking even for personal use.

### 4a. Create Login with Amazon Security Profile

1. Go to [Login with Amazon Console](https://developer.amazon.com/loginwithamazon/console/site/lwa/overview.html)
2. **Create a New Security Profile**
3. Name: any name, Privacy Notice URL: `https://www.example.com/privacy`
4. Note the **Client ID** and **Client Secret**
5. Go to security profile → **Privacy Notice** tab → add `https://www.example.com/privacy`

### 4b. Configure Account Linking in Alexa Console

Go to **Build** → **Account Linking** and fill in:

| Field | Value |
|-------|-------|
| Authorization grant type | Auth Code Grant |
| PKCE Authorization | Off |
| Your Web Authorization URL | `https://www.amazon.com/ap/oa` |
| Access Token URI | `https://api.amazon.com/auth/o2/token` |
| Your Client ID | From step 4a |
| Your Secret | From step 4a |
| Your Authentication Scheme | HTTP Basic |
| Scope | `profile` (click + Add scope) |
| iOS Authorization URI | `https://www.amazon.com/ap/oa` |
| Android Authorization URI | `https://www.amazon.com/ap/oa` |

Enable both toggles:
- Allow users to link their account from within your application or website
- Allow users to authenticate using your mobile application

**Save**, then copy the **Alexa Redirect URLs** shown at the bottom of the page.

### 4c. Add Redirect URLs to Security Profile

1. Go to [Login with Amazon Console](https://developer.amazon.com/loginwithamazon/console/site/lwa/overview.html)
2. Security profile → gear icon → **Web Settings** → **Edit**
3. Add all Alexa Redirect URLs to **Allowed Return URLs**
4. Save

**Note:** If you get "Access Denied" when saving return URLs, ensure the security profile has a Privacy Notice URL set (step 4a.5).

## 5. Enable Skill & Discover Devices

1. Open **Alexa app** on your phone
2. Go to **More → Skills & Games → Your Skills → Dev**
3. Find **TV Control** → tap **Enable**
4. Sign in with the same Amazon account your Echo is registered to
5. Device discovery triggers automatically after account linking

You can also say: **"Alexa, discover my devices"**

Expected result: Alexa finds "Living Room TV" and "Bedroom TV"

## 6. Test Commands

| Say | Expected |
|-----|----------|
| "Alexa, turn on Living Room TV" | TV powers on |
| "Alexa, turn off Bedroom TV" | TV powers off |
| "Alexa, volume up on Living Room TV" | Volume increases |
| "Alexa, mute Bedroom TV" | TV mutes |
| "Alexa, switch to HDMI 1 on Living Room TV" | Input changes |
| "Alexa, channel up on Bedroom TV" | Channel changes |

**Note:** App launching is not yet supported — Alexa.Launcher is not a standard Smart Home interface. May be added later via custom skill or RemoteVideoPlayer.

## No Certification Needed

For personal use, keep the skill in **Development** mode. It works indefinitely on your account without publishing or certification.

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| Skill won't enable | Account linking not configured | Complete section 4 above |
| "Cannot connect to device" | Lambda not invoked | Check locale matches Echo marketplace (EN-IN for India) |
| Discovery finds no devices | Lambda error | Check CloudWatch logs: `aws logs` commands in setup-aws.md |
| Developer account suspended | Account name resembles a company/brand | Appeal via Amazon contact form, explain personal use |
