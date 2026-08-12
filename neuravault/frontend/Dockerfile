FROM node:20-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy application code
COPY . .

# Build the app
RUN npm run build

# Create non-root user and grant ownership of application files
RUN addgroup -g 1000 neuravault && adduser -D -u 1000 -G neuravault neuravault && chown -R neuravault:neuravault /app

USER neuravault

EXPOSE 3000

CMD ["npm", "start"]
