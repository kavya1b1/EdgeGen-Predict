FROM nginx:alpine

# Copy frontend files
COPY . /usr/share/nginx/html

# Custom nginx config to proxy /api to backend
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
