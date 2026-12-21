# CitationPro - Frontend (Next.js + Tailwind CSS)

Client Demo Dashboard for the Local SEO Citation Agent.

## Local Run
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

## Environment Variable
Create `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Vercel Deploy Guide
1. Push the `frontend/` folder to a GitHub repository.
2. Go to https://vercel.com -> Add New Project -> select your repository.
3. Set Root Directory to `frontend`.
4. Under Environment Variables, add `NEXT_PUBLIC_API_URL` = your backend URL.
5. Click Deploy.
