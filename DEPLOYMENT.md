# Deployment Guide

Complete deployment instructions for the Cardinal Health Fleet Orchestration system.

## 🚀 Production Build

```bash
# Install dependencies
npm install

# Build for production
npm run build

# The dist/ folder contains the production-ready static files
```

**Build Output:**
- `dist/index.html` - Main HTML file with SEO meta tags
- `dist/assets/` - Optimized JS/CSS bundles with code splitting
- `dist/favicon.svg` - Application icon

**Bundle Sizes:**
- Main bundle: 42 KB (gzipped: 10.85 KB)
- React vendor: 162 KB (gzipped: 52.94 KB)
- Chart vendor: 393 KB (gzipped: 106.77 KB)
- Three.js vendor: 960 KB (gzipped: 270.61 KB)
- CSS: 26 KB (gzipped: 4.72 KB)

**Total:** ~1.58 MB minified, ~445 KB gzipped

## 📦 GitHub Pages Deployment

The project is pre-configured for GitHub Pages with base path `/demo-multi-vendor-fleet-orchestration-demo-fo/`.

### Option 1: Manual Deployment

```bash
# Build the project
npm run build

# Create gh-pages branch (first time only)
git checkout -b gh-pages

# Copy dist contents to root
cp -r dist/* .

# Commit and push
git add .
git commit -m "Deploy to GitHub Pages"
git push origin gh-pages
```

### Option 2: GitHub Actions (Automated)

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy to GitHub Pages

on:
  push:
    branches: [ main ]

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '18'
          
      - name: Install dependencies
        run: npm install
        
      - name: Build
        run: npm run build
        
      - name: Deploy to GitHub Pages
        uses: peaceiris/actions-gh-pages@v3
        with:
          github_token: ${{ secrets.GITHUB_TOKEN }}
          publish_dir: ./dist
          cname: your-domain.com  # Optional: add custom domain
```

**Enable GitHub Pages:**
1. Go to repository Settings → Pages
2. Select `gh-pages` branch as source
3. Site will be live at: `https://<username>.github.io/<repo-name>/`

## 🐳 Docker Deployment

### Full Stack (Frontend + Backend)

```bash
# Build and run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

This starts:
- Frontend (nginx): `http://localhost:80`
- Backend API: `http://localhost:8000`

### Frontend Only

```dockerfile
FROM nginx:alpine

COPY dist/ /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
```

Build and run:

```bash
docker build -t cardinal-fleet-frontend .
docker run -p 80:80 cardinal-fleet-frontend
```

## ☁️ Cloud Deployment

### Vercel

1. Install Vercel CLI:
```bash
npm install -g vercel
```

2. Deploy:
```bash
vercel --prod
```

Or connect your GitHub repository in the Vercel dashboard for automatic deployments.

**vercel.json:**
```json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "cleanUrls": true,
  "trailingSlash": false,
  "rewrites": [
    { "source": "/(.*)", "destination": "/index.html" }
  ]
}
```

### Netlify

1. Install Netlify CLI:
```bash
npm install -g netlify-cli
```

2. Deploy:
```bash
netlify deploy --prod
```

**netlify.toml:**
```toml
[build]
  command = "npm run build"
  publish = "dist"

[[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200
```

### AWS S3 + CloudFront

1. Build the project:
```bash
npm run build
```

2. Upload to S3:
```bash
aws s3 sync dist/ s3://your-bucket-name --delete
```

3. Configure CloudFront:
- Origin: S3 bucket
- Default Root Object: `index.html`
- Error Pages: 404 → `/index.html` (for client-side routing)

### Google Cloud Platform (GCS + CDN)

```bash
# Build
npm run build

# Upload to GCS
gsutil -m rsync -r dist/ gs://your-bucket-name

# Make bucket public
gsutil iam ch allUsers:objectViewer gs://your-bucket-name
```

## 🔧 Environment Configuration

### Production Environment Variables

Create `.env.production`:

```env
VITE_API_BASE_URL=https://api.delby.ai
VITE_WS_URL=wss://api.delby.ai
```

The build system will inject these at build time.

### Backend API Configuration

For production, update `python/inference.py`:

```python
# Enable CORS for your domain
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-domain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## 🌐 Custom Domain

### GitHub Pages

1. Add `CNAME` file to `public/` folder:
```
your-domain.com
```

2. Configure DNS:
```
Type: CNAME
Host: www
Value: <username>.github.io
```

3. Enable HTTPS in GitHub Pages settings

### Vercel/Netlify

1. Add domain in dashboard
2. Update DNS records as instructed
3. SSL certificates are automatically provisioned

## 📊 Performance Optimization

### CDN Configuration

Recommended cache headers:

```nginx
# HTML (no cache)
location / {
  add_header Cache-Control "no-cache, must-revalidate";
}

# Static assets (long cache)
location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
  add_header Cache-Control "public, max-age=31536000, immutable";
}
```

### Compression

Enable gzip/brotli compression:

```nginx
gzip on;
gzip_types text/plain text/css application/json application/javascript text/xml application/xml text/javascript;
gzip_comp_level 6;
```

### Code Splitting Analysis

Analyze bundle sizes:

```bash
npm run build -- --mode=analyze
```

## 🔒 Security Checklist

- [ ] Enable HTTPS/TLS
- [ ] Configure Content Security Policy (CSP)
- [ ] Set security headers (X-Frame-Options, X-Content-Type-Options)
- [ ] Enable rate limiting on API
- [ ] Add API authentication
- [ ] Configure CORS properly
- [ ] Use environment variables for secrets
- [ ] Enable DDoS protection (CloudFlare, AWS Shield)

## 📈 Monitoring

### Frontend Monitoring

Recommended tools:
- **Sentry** - Error tracking
- **Google Analytics** - User analytics
- **Vercel Analytics** - Performance monitoring

Add to `index.html`:

```html
<script src="https://cdn.sentry.io/..." crossorigin="anonymous"></script>
```

### Backend Monitoring

Add to `inference.py`:

```python
from prometheus_client import Counter, Histogram

prediction_counter = Counter('predictions_total', 'Total predictions')
prediction_latency = Histogram('prediction_latency_seconds', 'Prediction latency')
```

## 🧪 Pre-Deployment Testing

```bash
# Build production bundle
npm run build

# Test production build locally
npm run preview

# Check for broken links
npx broken-link-checker http://localhost:4173

# Lighthouse audit
npx lighthouse http://localhost:4173 --view
```

## 📝 Deployment Checklist

- [ ] All tests passing
- [ ] Production build successful
- [ ] Environment variables configured
- [ ] API endpoints updated
- [ ] SEO meta tags verified
- [ ] Social sharing images added
- [ ] Analytics/monitoring configured
- [ ] Security headers enabled
- [ ] HTTPS enabled
- [ ] Custom domain configured (if applicable)
- [ ] CDN cache invalidation tested
- [ ] Error pages working (404, 500)
- [ ] Mobile responsiveness verified
- [ ] Performance audit completed (Lighthouse score >90)

## 🚨 Rollback Procedure

If deployment fails:

1. **GitHub Pages:**
```bash
git revert HEAD
git push origin gh-pages
```

2. **Vercel/Netlify:**
   - Go to dashboard → Deployments
   - Select previous working deployment
   - Click "Promote to Production"

3. **Docker:**
```bash
docker-compose down
docker-compose up -d --build
```

## 📞 Support

For deployment issues:
- Email: support@delby.ai
- Docs: https://delby.ai/docs/deployment

---

Last updated: 2026-04-17
