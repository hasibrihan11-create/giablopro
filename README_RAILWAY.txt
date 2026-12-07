RAILWAY DEPLOYMENT — DIABLO GLORY WEB

1. Upload/push the full contents of this folder to your GitHub repository.
2. In Railway, create a project and deploy that repository.
3. Railway should install requirements.txt and use railway.json / Procfile.
4. Generate a public domain in Railway Settings > Networking.
5. Set these Variables in Railway:
   DIABLO_ADMIN_USER = your chosen username
   DIABLO_ADMIN_PASS = a long unique password
   DIABLO_SECRET_KEY = a long random secret
6. Redeploy after adding variables.

The web panel listens on Railway's PORT variable.
The bot engine is NOT automatically started on web deployment; use Start Engine from the dashboard.
Keep one replica to avoid multiple engine processes.

If deployment still fails, copy the Railway Deploy Logs and Runtime Logs, especially the first Python traceback.
