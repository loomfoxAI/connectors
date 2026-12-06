# Adding a connector

1. Make a folder `connectors/<id>/`. The id is lowercase letters, digits and
   dashes, and is usually the product name: `figma`, `google-calendar`.
2. Add `connector.toml`:

   ```toml
   id = "linear"
   name = "Linear"
   description = "Issues, projects and cycles."      # 80 characters at most
   category = "issues"    # code, payments, email, design, chat, issues, docs,
                          # calendar, storage, data, other
   homepage = "https://linear.app/docs/mcp"          # where the server is documented
   brand_color = "#5E6AD2"
   access = ["read", "write"]   # read, write, draft, post, admin

   [server]               # a hosted server
   transport = "http"
   url = "https://mcp.linear.app/mcp"
   auth = "oauth"         # oauth, api_key or none
   ```

   For a server that runs on the user's Mac, use `[server.local]` (or make
   `[server]` itself stdio):

   ```toml
   [server.local]
   transport = "stdio"
   runner = "npx"                 # npx or uvx
   package = "@stripe/mcp"        # plain registry name, no version, path or URL
   version = "0.3.4"              # exact version, never latest
   args = ["--tools=all"]         # simple flags only, never runner options
   secrets = ["STRIPE_SECRET_KEY"] # env vars Loomfox asks the user for
   ```

   Only these keys are accepted; anything else fails the check. There is no
   `publisher` or `status`: new connectors show as "Community" in Loomfox
   until a maintainer adds them to `verified.toml`.

3. Add `logo.svg`: a single-colour mark in a `0 0 24 24` viewBox, 16 KB at
   most, filled with the brand colour. Plain shapes only: no doctype, comments,
   scripts, links, styles or event attributes. Loomfox uses a copy rebuilt from
   the allowed parts, never your file as-is.
4. Run `python3 scripts/validate.py` (Python 3.11 or newer) and open a pull request.

Never put keys, tokens or personal data in a connector.
