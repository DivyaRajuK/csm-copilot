# csmcopilot.online: VPS setup

The web app runs on the same VPS as cloudandsre.com, in one Docker container
bound to `127.0.0.1:8094`. Caddy terminates TLS for `csmcopilot.online` and proxies
to it. Every push to `main` deploys automatically through
[`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml).

**Hosted mode.** The container sets `CSM_COPILOT_HOSTED=1`. Visitors bring their
own Claude, Gemini or OpenAI key for chat. The key is held in memory for that
visitor's session only. It is never written to disk, never put in the server
environment and never seen by other visitors. Server-side keys are ignored. The
Today, Portfolio, Growth and Account tabs need no key. **Don't add an API key to
`docker-compose.yml`:** hosted mode ignores it, and without hosted mode every
visitor's chat would run on it.

## How a deploy works

```
push to main ─▶ CI: pytest + build the image and boot it with this compose file
             ─▶ rsync the repo to /opt/csm-copilot/src on the VPS
             ─▶ docker compose -f deploy/docker-compose.yml up -d --build
             ─▶ health check on 127.0.0.1:8094, then through Caddy if PUBLIC_URL is set
```

The image is built on the VPS. Dependencies sit in their own layer, so a
code-only change rebuilds in seconds. If the build fails, the running container
is left as it was. Pull requests and other branches run the same CI without
deploying. README, `docs/` and `examples/` changes don't trigger a deploy.

## One-time setup

1. **DNS.** At the registrar for csmcopilot.online, add two A records pointing at the VPS IP
   (the same IP as cloudandsre.com): `@` (csmcopilot.online) and `www`.

2. **Deploy key.** Make a key just for this repo, so either one can be revoked
   on its own. On your Mac:
   ```bash
   ssh-keygen -t ed25519 -N "" -C "github-actions csm-copilot" -f ~/.ssh/csm-copilot-deploy
   ssh-copy-id -i ~/.ssh/csm-copilot-deploy.pub root@cloudandsre.com
   ```

3. **GitHub secrets** on `DivyaRajuK/csm-copilot`. Secrets are per repo, so the
   cloudandsre-site ones don't carry over:
   ```bash
   gh secret set DEPLOY_SSH_KEY --repo DivyaRajuK/csm-copilot < ~/.ssh/csm-copilot-deploy
   gh secret set DEPLOY_HOST --repo DivyaRajuK/csm-copilot --body cloudandsre.com
   ```

4. **First deploy.** Push to `main`, or run **Deploy csmcopilot.online** from the
   Actions tab. On the VPS, `curl -fsS http://127.0.0.1:8094/api/health`
   should print `{"status":"ok"}`.

5. **Caddy.** Append the two blocks in [`Caddyfile`](Caddyfile) to the VPS
   Caddyfile, then:
   ```bash
   caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy
   ```
   Caddy gets the certificates once DNS resolves to the VPS. It streams
   the chat's Server-Sent Events with no extra config.

6. **Public check (optional).** Once https://csmcopilot.online loads, have each
   deploy also check it through Caddy:
   ```bash
   gh variable set PUBLIC_URL --repo DivyaRajuK/csm-copilot --body https://csmcopilot.online
   ```

## Operations

- **Logs:** `docker logs -f csm-copilot`
- **Which commit is live:** `cat /opt/csm-copilot/src/REVISION`
- **Restart:** `cd /opt/csm-copilot/src && docker compose -f deploy/docker-compose.yml restart`
- **Roll back:** `git revert` the bad commit and push. Or run the deploy
  workflow from the Actions tab on an older branch or tag.
- **Nothing to back up.** The app is stateless: the data ships in the image, and
  visitor keys and chats live only in memory.

## Notes

- Host port is **8094**: 8080/8081/8082 are Apache (ISPConfig), 8092 is
  remark42 and 8093 is listmonk.
- The container runs as a non-root user with all capabilities dropped and a
  1 GB memory cap. One uvicorn process serves the web app (`/`), the JSON API
  (`/api/...`) and chat; it listens on 8000 inside the container.
- The deploy connects as `root`, the same as the cloudandsre-site deploy. It
  only needs to write `/opt/csm-copilot` and run `docker compose`, so a
  dedicated user in the `docker` group would also work.
