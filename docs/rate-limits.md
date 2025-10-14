# X API Rate Limits (Free Tier)

| Endpoint | Limit | Window | Notes |
| --- | --- | --- | --- |
| `GET /2/tweets/search/recent` | 450 requests | 15 minutes | Free tier may be lower; confirm post-activation. |
| `GET /2/users` | 75 requests | 15 minutes | Batch lookups recommended. |

> Update this table once the keys are verified in production; use app/config/settings.py for canonical values.
