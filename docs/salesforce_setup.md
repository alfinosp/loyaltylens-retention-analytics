# Salesforce Developer Edition setup

The reverse ETL (`src/reverse_etl/push_to_salesforce.py`) upserts Account records through the Bulk API.

## 1. Custom fields on Account

Setup → Object Manager → Account → Fields & Relationships → New:

| Field label | API name | Type |
|---|---|---|
| LoyaltyLens Merchant Id | `LoyaltyLens_Merchant_Id__c` | Text(10), **Unique, External ID** |
| Health Score | `Health_Score__c` | Number(3, 0) |
| Health Tier | `Health_Tier__c` | Picklist: Healthy, Watch, At Risk |
| Primary Risk Driver | `Primary_Risk_Driver__c` | Text(80) |
| MRR | `MRR__c` | Currency(16, 2) |
| Next Renewal Date | `Next_Renewal_Date__c` | Date |
| LoyaltyLens Synced At | `LoyaltyLens_Synced_At__c` | Date/Time |

Keep the default field-level security (System Administrator: visible, editable) and add them to the page layout.

## 2. External Client App (OAuth client credentials)

New orgs have SOAP `login()` disabled, so username + password + security token does not work
("Failed: SOAP Login Disabled" in Login History). Use OAuth instead:

1. Setup → External Client App Manager → New External Client App (distribution: Local).
2. API (Enable OAuth Settings): any callback URL (e.g. `http://localhost:1717/OauthRedirect`), scope
   **Manage user data via APIs (api)**, tick **Enable Client Credentials Flow**.
3. After creating: Policies → Edit → OAuth Policies → **Enable Client Credentials Flow**, set **Run As** to
   an admin user, Save.
4. Settings → OAuth Settings → **Consumer Key and Secret** (needs an email verification code).

## 3. Secrets (Databricks secret scope used by the job)

```bash
databricks secrets create-scope loyaltylens
databricks secrets put-secret loyaltylens SF_DOMAIN         # My Domain without ".salesforce.com", e.g. yourorg-dev-ed.develop.my
databricks secrets put-secret loyaltylens SF_CLIENT_ID      # Consumer Key
databricks secrets put-secret loyaltylens SF_CLIENT_SECRET  # Consumer Secret
```

For local runs, set the same names as environment variables instead.

## Troubleshooting

Setup → Login History shows the exact reason for every failed API login (invalid password, SOAP disabled, ...).
