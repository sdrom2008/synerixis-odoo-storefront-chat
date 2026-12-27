# Part of Synerixis Storefront Chat. License: LGPL-3.
import re
from urllib.parse import urlsplit

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Same service addresses as the Synerixis storefront chat widget.
SYNERIXIS_API_BASE = 'https://api.synerixis.com'
SYNERIXIS_SCRIPT_URL = 'https://api.synerixis.com/static/shoplazza/synerixis-chat.js'
SYNERIXIS_STYLE_URL = 'https://api.synerixis.com/static/shoplazza/synerixis-chat.css'
# Inbound path for Odoo storefronts. Present in the local Synerixis service;
# the live service does not serve it until that change is deployed.
SYNERIXIS_ODOO_CHAT_PATH = '/api/webhook/odoo/chat'

WIDGET_KEY_RE = re.compile(r'^[A-Za-z0-9._-]{8,256}$')
_KEY_ATTR_RE = re.compile(r"""data-widget-key\s*=\s*["']([^"']+)["']""", re.I)
_SHOP_ATTR_RE = re.compile(r"""(?<![\w-])data-shop\s*=\s*["']([^"']+)["']""", re.I)
_LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
_HOST_RE = re.compile(r'^(?:' + _LABEL + r'\.)+' + _LABEL + r'$')
_IPV4_RE = re.compile(r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$')
_PATH_SEG_RE = re.compile(r'^[a-z0-9._~-]+$')



def extract_widget_key(raw):
    """Accept a widget key, or a pasted chat script that contains data-widget-key."""
    if not raw or not isinstance(raw, str):
        return ''
    text = raw.strip()
    if not text or len(text) > 20000:
        return ''
    if WIDGET_KEY_RE.match(text):
        return text
    match = _KEY_ATTR_RE.search(text)
    if match:
        key = match.group(1).strip()
        if WIDGET_KEY_RE.match(key):
            return key
    return ''


def extract_shop_from_paste(raw):
    """Read data-shop from a pasted chat script, normalized. '' when absent."""
    if not raw or not isinstance(raw, str):
        return ''
    match = _SHOP_ATTR_RE.search(raw)
    if not match:
        return ''
    return normalize_shop_identity(match.group(1))


def looks_like_store_secret(raw):
    if not raw or not isinstance(raw, str):
        return False
    if re.search(r'consumer[\s_-]*(key|secret)', raw, re.I):
        return True
    if re.search(r'(?<![A-Za-z0-9])(ck|cs)_[A-Za-z0-9]{20,}', raw):
        return True
    return False

def normalize_shop_identity(value):
    """Return host[:port][/path] in lowercase, without scheme, query or credentials.

    Returns '' when the value is empty or not a usable shop identity.
    """
    if not value or not isinstance(value, str):
        return ''
    text = value.strip().lower()
    if not text:
        return ''
    if '://' not in text:
        text = 'https://' + text
    try:
        parts = urlsplit(text)
        host = parts.hostname or ''
        port = parts.port
    except ValueError:
        return ''
    if parts.username or parts.password or not host:
        return ''
    if not (host == 'localhost' or _IPV4_RE.match(host) or (_HOST_RE.match(host) and len(host) <= 253)):
        return ''
    identity = host
    if port and port != 443 and 1 <= port <= 65535:
        identity += ':%d' % port
    path = (parts.path or '').rstrip('/')
    if path:
        for seg in path.lstrip('/').split('/'):
            if not seg or seg in ('.', '..') or not _PATH_SEG_RE.match(seg):
                return ''
        identity += path
    return identity


class Website(models.Model):
    _inherit = 'website'

    def _synerixis_normalize_widget_paste(self, vals):
        raw = vals.get('synerixis_chat_widget_key')
        if not isinstance(raw, str) or not raw.strip():
            return vals
        key = extract_widget_key(raw)
        if not key:
            return vals
        vals = dict(vals)
        vals['synerixis_chat_widget_key'] = key
        pasted_shop = extract_shop_from_paste(raw)
        if pasted_shop and not (vals.get('synerixis_chat_shop') or '').strip():
            if not self or not any((w.synerixis_chat_shop or '').strip() for w in self):
                vals['synerixis_chat_shop'] = pasted_shop
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._synerixis_normalize_widget_paste(vals) for vals in vals_list]
        return super().create(vals_list)

    def write(self, vals):
        vals = self._synerixis_normalize_widget_paste(vals)
        return super().write(vals)

    synerixis_chat_enabled = fields.Boolean(
        string="Show the Synerixis chat button",
        default=False,
    )
    synerixis_chat_widget_key = fields.Char(
        string="Synerixis widget key",
        help="Widget key of this website's chat script in the Synerixis workbench.",
    )
    synerixis_chat_shop = fields.Char(
        string="Synerixis shop address",
        help="Shop address as connected in Synerixis. Leave empty to use this website's domain.",
    )

    @api.constrains('synerixis_chat_widget_key')
    def _check_synerixis_chat_widget_key(self):
        for website in self:
            raw = (website.synerixis_chat_widget_key or '').strip()
            if raw and looks_like_store_secret(raw):
                raise ValidationError(_(
                    "Paste the widget key or the chat script, not a store key or a password."
                ))
            if raw and not extract_widget_key(raw):
                raise ValidationError(_(
                    "The Synerixis widget key may only contain letters, digits, '.', '_' and '-', "
                    "and must be 8 to 256 characters long. Paste the widget key, or the whole chat script."
                ))

    @api.constrains('synerixis_chat_shop')
    def _check_synerixis_chat_shop(self):
        for website in self:
            shop = (website.synerixis_chat_shop or '').strip()
            if shop and not normalize_shop_identity(shop):
                raise ValidationError(_(
                    "The Synerixis shop address must be a host name, optionally with a port "
                    "or a subfolder, for example shop.example.com."
                ))

    def synerixis_chat_shop_identity(self):
        """Shop identity sent as data-shop."""
        self.ensure_one()
        website = self.sudo()
        for candidate in (website.synerixis_chat_shop, website.domain):
            identity = normalize_shop_identity(candidate)
            if identity:
                return identity
        return ''

    def synerixis_chat_values(self):
        """Values for the storefront widget, or False when it must not be shown.

        Called from the website layout template. Reads with sudo because public
        visitors cannot read website settings fields.
        """
        self.ensure_one()
        website = self.sudo()
        raw_key = (website.synerixis_chat_widget_key or '').strip()
        key = extract_widget_key(raw_key)
        if not website.synerixis_chat_enabled or not key:
            return False
        shop = website.synerixis_chat_shop_identity()
        if not shop:
            shop = extract_shop_from_paste(raw_key)
        if not shop:
            try:
                from odoo.http import request
                shop = normalize_shop_identity(request.httprequest.host if request else '')
            except Exception:  # noqa: BLE001 - no request while rendering outside HTTP
                shop = ''
        if not shop:
            return False
        return {
            'shop': shop,
            'widget_key': key,
            'api_base': SYNERIXIS_API_BASE,
            'chat_url': SYNERIXIS_API_BASE + SYNERIXIS_ODOO_CHAT_PATH,
            'direct_path': SYNERIXIS_ODOO_CHAT_PATH,
            'script_url': SYNERIXIS_SCRIPT_URL,
            'style_url': SYNERIXIS_STYLE_URL,
        }
