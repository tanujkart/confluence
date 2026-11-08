# Alternative to zip deploy: build once, run on App Service for Containers / Container Apps / anywhere.
FROM python:3.12-slim
WORKDIR /app
COPY requirements-azure.txt .
RUN pip install --no-cache-dir -r requirements-azure.txt
COPY app.py startup.sh ./
COPY grantscout ./grantscout
COPY .streamlit ./.streamlit
COPY data/agencies ./data/agencies
COPY data/eval_summary.json ./data/
COPY data/cache/live_opps.json data/cache/hist_opps.json data/cache/awards_raw.json ./data/cache/
ENV PORT=8000 GRANTSCOUT_DATA=/app/data GRANTSCOUT_DB=/home/grantscout/app.sqlite
EXPOSE 8000
CMD ["bash", "startup.sh"]
