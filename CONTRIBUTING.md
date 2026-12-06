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
   publisher = "vendor"   # "vendor" if the company runs the server, else "community"
   status = "community"   # maintainers change this to "verified"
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
   package = "@stripe/mcp"
   version = "0.3.4"              # exact version, never latest
   args = ["--tools=all"]
   secrets = ["STRIPE_SECRET_KEY"] # env vars Loomfox asks the user for
   ```

3. Add `logo.svg`: a single-colour mark in a `0 0 24 24` viewBox, 16 KB at
   most, filled with the brand colour. Plain shapes only.
4. Run `python3 scripts/validate.py` (Python 3.11 or newer) and open a pull request.

Never put keys, tokens or personal data in a connector.
