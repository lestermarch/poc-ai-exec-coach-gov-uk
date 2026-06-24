# Frontend (Express + GOV.UK Design System) container.
FROM node:20-slim

WORKDIR /app

# Install deps (incl. dev: sass + esbuild are needed for the build step).
COPY package.json package-lock.json ./
RUN npm ci

# Build the CSS/JS assets, then bring in the app source.
COPY assets ./assets
RUN npm run build
COPY app ./app

ENV PORT=3000
EXPOSE 3000

CMD ["node", "app/server.js"]
