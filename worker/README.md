# Profile Views Cloudflare Worker

Lightweight Cloudflare Worker + KV counter for tracking GitHub profile views via `/pixel.svg` and exposing the read-only count at `/stats`.

## Setup (PowerShell)

1. Log in to Cloudflare Wrangler from the `worker` directory:

   ```powershell
   cd worker
   npx wrangler login
   ```

2. Create the KV namespace and copy the returned `id` into `worker/wrangler.toml` (replacing `REPLACE_WITH_YOUR_KV_NAMESPACE_ID`):

   ```powershell
   npx wrangler kv namespace create VIEWS
   ```

3. (Optional) Seed an initial count if migrating from an existing counter:

   ```powershell
   npx wrangler kv key put --binding=VIEWS --remote total 0
   ```

4. Deploy the Worker:

   ```powershell
   npx wrangler deploy
   ```

   If `wosonday.id.vn` is managed on Cloudflare DNS, you can optionally uncomment the `routes` block in `worker/wrangler.toml` to serve it at `https://views.wosonday.id.vn`.

5. Configure GitHub Actions:
   - Open the repository on GitHub: **Settings -> Secrets and variables -> Actions -> Variables**.
   - Add a repository variable named `PROFILE_VIEWS_URL` with value `https://<your-worker-host>/stats` (for example `https://wosonday-profile-views.<your-subdomain>.workers.dev/stats` or `https://views.wosonday.id.vn/stats`).

6. Enable the tracking pixel in `README.md`:
   - Uncomment the `<img src=".../pixel.svg" width="1" height="1" alt="" />` tag at the bottom of `README.md` and replace the URL with your deployed Worker's `/pixel.svg` URL.
