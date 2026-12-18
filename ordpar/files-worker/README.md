# The Ordpar files Worker

A Cloudflare Worker with no script that serves two kinds of the site's files as static assets, on
its free `workers.dev` address, `https://ordpar-files.ordpar.workers.dev`:

- the offline copy's packs and bundles, `/offline/<name>.<hash>.bin`, which a reader downloads with
  "Keep the whole dictionary on this device" and which an installed copy fetches when it updates
  ([`../docs/offline-app.md`](../docs/offline-app.md) § 5, § 6, § 9);
- the audio names files in order, `/audio/o/<k>.<hash>.json`, the list a sound icon looks its
  recording up in ([`../docs/build-site.md`](../docs/build-site.md) § The audio).

Everything else of the site, `/offline/version.json` and `/offline/manifest.json` included, is served
by GitHub Pages at `https://ordpar.no`. Every file here is named by a hash of its content, so its
bytes never change under its name.

The site's scripts fetch these files from this Worker only on `https://ordpar.no` itself
(`ordpar/site/offline.js` and `ordpar/site/audio.js`, `FILES`); on any other origin, such as a look
build or the tests, they fetch the same paths from the page's own host, where the build left them in
`ordpar/out/`. An offline pack is stored in the reader's browser under its path on ordpar.no,
`/offline/<name>`, wherever it was fetched from, so the service worker reads it the same way.

The site's service worker (`ordpar/root/sw.js`) fetches packs from here too. A copy kept since
before the packs moved here runs an older `offline.js`, which asks `https://ordpar.no` itself for
`/offline/<name>.bin`; on that origin the service worker answers such a request with the same path
fetched from this Worker, so the copy updates ([`../docs/offline-app.md`](../docs/offline-app.md)
§ 4, § 6). To this Worker the request looks like the page's own: CORS, from `https://ordpar.no`.

## Files

| Path | What |
|---|---|
| `wrangler.jsonc` | the configuration: the name `ordpar-files`, `workers_dev`, no script, no binding, Workers Logs off; the assets folder is given at the deploy with `--assets` |
| `_headers` | the response headers, copied into the assets folder by `ordpar/deploy.py prepare` |
| `package.json` | Wrangler pinned (`bun install` puts it in `node_modules/`, git-ignored) |

There is no assets folder in the repository. `python ordpar/deploy.py prepare` fills one outside it
(`files_assets` in `ordpar/local-paths.json`, else `ordpar-files` beside the deploy clone) and prints
the one command that uploads it; see [`../docs/build-site.md`](../docs/build-site.md) § The deploy.

## What it answers

| Request | Answer |
|---|---|
| `GET` or `HEAD` of a file the deployed folder holds | **200**, the file, `ETag` |
| any other path, `/` included | **404**, no body |
| `/_headers` | **404** (the file configures the Worker and is never served) |

**Headers** (`_headers`) on everything under `/offline/` and `/audio/`:

- `Access-Control-Allow-Origin: https://ordpar.no`, never `*`: the site reads these files with
  `fetch`, which needs it; any other site's page cannot read them.
- `Cache-Control: public, max-age=31536000, immutable`: a file never changes under its name.
- `X-Content-Type-Options: nosniff`.

`/files.json`, the list of every file the folder holds with its size and SHA-256, carries
`Cache-Control: no-store`; the deploy reads it before it publishes the site (below).

The content type follows the extension: `application/octet-stream` for a pack, which is gzip but
labelled so that nothing unpacks it on the way, and `application/json` for a names file.

**Requests run no code.** A request for a static asset never invokes a Worker script, so it is free
and does not count against the account's 100,000 Worker requests a day, which the audio Worker and
the receiver share ([`../audio-worker/README.md`](../audio-worker/README.md) § The daily limit).

**Privacy.** Workers Logs, traces and Logpush are off in `wrangler.jsonc`, as for the other two
Workers. Nothing here sets or reads a cookie, and the site sends none with these requests.

## What it keeps

The folder each deploy uploads holds the files the build being published names, and also every
file named by the snapshots the deploy keeps: the last three published, the live one and the one a
rollback would restore. For such a snapshot from before the packs moved here, which holds its
packs itself, the deploy copies its packs into the folder from the snapshot: a copy already on a
later build fetches a restored snapshot's packs from this Worker. A page left open across a deploy,
an installed copy updating, and a rollback therefore never ask for a file that is gone. Files that no kept snapshot names drop out of
the next upload. The tools never delete anything on Cloudflare; an earlier version of the Worker
keeps its own files there.

Cloudflare allows 20,000 files per version of a Worker and 25 MiB per file; `prepare` refuses above
either. A build names about 300 packs and about 225 names files, and most of them keep their names
from one build to the next, so a folder holding five builds stays far under the limit.

## Tests

`python ordpar/tests/test_ordpar_filesworker156.py` from the repository root (part of every test
run): the headers rule by rule, the configuration, and the address that `offline.js`, `audio.js`,
`sw.js` and `deploy.py` name. Where Node is on `PATH` and `node_modules/` is installed here, it also serves
a small folder under `wrangler dev --local` and checks the headers as the Workers runtime applies
them; without them that part is skipped, saying why. The deploy's side is
`test_ordpar_deploy156.py`; a copy from before the move updating through the service worker,
`test_ordpar_browser_copies156.py`.

## A local run

Wrangler runs under Node (under `bun x`, `wrangler dev` cannot answer and `deploy` exits with nothing
done). From this folder, after `bun install`, with a folder laid out as the deploy lays it out:

```bash
NODE=<a Node folder>
env -u CLOUDFLARE_API_TOKEN -u CLOUDFLARE_ACCOUNT_ID PATH="$NODE:$PATH" npx wrangler dev --local \
  --port 8156 --ip 127.0.0.1 --assets <the folder> --persist-to <a scratch folder>
curl -s -D - -o /dev/null http://127.0.0.1:8156/files.json
```

`wrangler dev` writes a `.wrangler/` folder here (git-ignored); delete it afterwards.

## Deploying

1. **The token.** A Cloudflare Account API token with **Workers Scripts · Write** and **Account
   Settings · Read** on the account. Keep it in the environment variable `ORDPAR_FILES_TOKEN`,
   never in a file here; the deploy command passes it to Wrangler for that one command.
2. **Node** first on `PATH` for the command, and `bun install` here once.
3. **The command** is the one `python ordpar/deploy.py prepare` prints (and records for `push`):

   ```bash
   cd ordpar/files-worker && env -u CLOUDFLARE_ACCOUNT_ID PATH="<Node folder>:$PATH" \
     CLOUDFLARE_API_TOKEN="$ORDPAR_FILES_TOKEN" npx wrangler deploy --assets "<the assets folder>"
   ```

   Wrangler uploads only the files Cloudflare does not hold yet. Run it after `prepare` and before
   `push`; `push` refuses until the Worker serves every file the snapshot names.
4. **The first deploy** creates the Worker. Every Worker on the account is
   `<worker>.<subdomain>.workers.dev`, and Ordpar's subdomain is `ordpar`, so this one is
   `ordpar-files.ordpar.workers.dev`. Afterwards, open it under **Workers & Pages** in the
   dashboard and check that Workers Logs (Observability) are off.
5. **Check it:**

   ```bash
   python ordpar/deploy.py files
   curl -s -D - -o /dev/null -A "ordpar-check" https://ordpar-files.ordpar.workers.dev/files.json
   curl -s -D - -o /dev/null --compressed -A "ordpar-check" https://ordpar-files.ordpar.workers.dev/audio/o/<a names file>
   ```

   `files` says it serves every file. The list answers `200` with `cache-control: no-store`; a names
   file `200` with `content-type: application/json`, the three headers above, and, where Cloudflare
   compresses JSON on `workers.dev`, `content-encoding`. `workers.dev` answers a request without a
   browser's or a tool's own `User-Agent` with error 1010.
