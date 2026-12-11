# Deployment checklist

## Streamlit Community Cloud
1. Sign in using the GitHub account that can access this repository.
2. Create an app from `jeevanpj/ALL_IN_ONE`.
3. Select branch `main` and main file `app.py`.
4. Deploy with the root `requirements.txt`.
5. Verify World News, Sports, India, Global Alerts, Command Center, Transport (live aircraft, OAG route search if secrets are configured, and previous-day airport history), Global Search after saving data, Global Map, Weather & Air, Earthquakes and World Economy.
6. Copy the generated app URL into the portfolio's ALL IN ONE project card only after the dashboard is publicly accessible.

No API secrets are required for the public connectors. OAG route schedules, connections and master-data lookups require the corresponding optional OAG secrets.

## Operational notes
- Streamlit Community Cloud may sleep inactive apps and has resource constraints that can change.
- Streamlit cache is used to reduce duplicate upstream API traffic.
- The app requests provider data on demand. It does not promise continuous background polling.
- For continuous scheduled collection, deploy a separate worker with a persistent store and provider-compliant polling intervals.
- Never commit real secrets into GitHub.
