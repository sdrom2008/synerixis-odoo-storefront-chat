# Synerixis Storefront Chat for Odoo

Odoo module `synerixis_storefront_chat`. Local project only. Not submitted to Odoo Apps, not pushed to any repository.

## What the module does

- Adds three settings per website, under Website settings, block "Synerixis Storefront Chat":
  show the chat button, widget key, shop address (optional).
- When the chat button is turned on and a widget key is saved, public website pages
  get the Synerixis storefront chat widget. The page loads the chat stylesheet and
  script from `https://api.synerixis.com/static/shoplazza/`, the same files the
  WooCommerce plugin uses.
- The widget uses the same markup and attributes as the existing storefront chat
  snippet: `data-shop`, `data-api-base`, `data-chat-path`, `data-widget-key`,
  `data-direct-path`.
- `data-shop` is the shop address from settings, otherwise the website domain,
  otherwise the request host. It is normalized to `host[:port][/path]`, lowercase,
  without scheme.
- If the page already has a Synerixis chat widget that the module did not add,
  a small script removes the module's widget so the page keeps one chat button.
- The widget is not rendered inside the website editor.
- The module stores no Synerixis service secret, password or store key. The widget
  key is the public key that appears in the page HTML of any storefront widget.

## Product name shown to the merchant

- Module description (`static/description/index.html`, the page shown in the Odoo Apps
  list inside the merchant's own database): names Synerixis Customer Support
  (Synerixis 智能客服) and says buyer messages from several stores arrive in one inbox,
  AI prepares a draft reply, and the merchant reviews and confirms it before it is sent.
  It says the module is free and that using the inbox and AI drafts requires a Synerixis
  account. It contains no links.
- Website settings, block "Synerixis Customer Support (Synerixis 智能客服)": the top of the
  block repeats that description and has two links, "Register a Synerixis account"
  (https://app.synerixis.com/login?mode=register) and "Sign in to Synerixis"
  (https://app.synerixis.com/login). The connection fields come after it.
- The storefront chat button shown to buyers has no product notice, registration link or ad.

## Inbox delivery

Buyer messages from an Odoo website do **not** reach a Synerixis inbox today.

What was checked, read-only, in the Synerixis main program (`/workspace/Synerixis`):

- There is no Odoo code, Odoo connection type, or Odoo inbound route. A search for
  "odoo" in the main repository finds no source file.
- The live service `https://api.synerixis.com/api/webhook/odoo/chat` returns 404.
- The existing storefront inbound routes are for Shoplazza, Shopify and WooCommerce.
  `POST /api/webhook/woocommerce/chat` accepts a message only when all of these hold:
  1. the shop in the message has an active WooCommerce connection
     (`FindActiveConnectionAsync` looks up platform `WOOCOMMERCE`);
  2. the `X-Synerixis-Signature` header matches the widget key derived for that
     WooCommerce connection (`synerixis-widget:v1:woocommerce:<shop>:<connection>`);
  3. the browser Origin or Referer matches the site bound to that connection.
- A WooCommerce connection can only be created by binding a site with WooCommerce
  REST consumer keys (`WooCommerceConnectService.BindAsync` calls
  `CheckConnectionAsync`). An Odoo website has no such keys.
- The cross-origin preflight for `/api/webhook/woocommerce/chat` from an unrelated
  origin returned no `Access-Control-Allow-Origin` header, so a browser on an Odoo
  domain would not be allowed to post there.

Because of this, the module points `data-chat-path` at
`https://api.synerixis.com/api/webhook/odoo/chat`. It does not send Odoo traffic to
the WooCommerce route, which would be rejected and would mix Odoo shops into the
WooCommerce platform.

What is missing before messages can arrive:

1. In the Synerixis service: an Odoo connection, a way for a merchant to connect an
   Odoo website and get a widget key for it, and an inbound route such as
   `/api/webhook/odoo/chat` (plus poll and image upload if those should work) that
   verifies the widget signature and stores the message in the merchant inbox.
2. Cross-origin access for the connected Odoo website origin on that route.
3. After that, confirm the path in this module matches the route that was added.

The main program was not changed.

## Install (local)

1. Put the `synerixis_storefront_chat` folder on the Odoo addons path.
2. Update the apps list and install "Synerixis Storefront Chat". It depends on Website.
3. Website settings: turn on "Show the chat button", enter the widget key, save.

Target version: Odoo 19.0.
