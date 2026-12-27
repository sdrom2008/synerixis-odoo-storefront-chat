# Part of Synerixis Storefront Chat. License: LGPL-3.
import re
from urllib.parse import urlsplit

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Same service addresses as the Synerixis storefront chat widget.
SYNERIXIS_API_BASE = 'https://api.synerixis.com'
SYNERIXIS_SCRIPT_URL = 'https://api.synerixis.com/static/shoplazza/synerixis-chat.js'
SYNERIXIS_STYLE_URL = 'https://api.synerixis.com/static/shoplazza/synerixis-chat.css'
# Intended inbound path for Odoo storefronts. The Synerixis service does not
# expose this path yet (see README.md, "Inbox delivery").
SYNERIXIS_ODOO_CHAT_PATH = '/api/webhook/odoo/chat'

WIDGET_KEY_RE = re.compile(r'^[A-Za-z0-9._-]{8,256}$')
_LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
_HOST_RE = re.compile(r'^(?:' + _LABEL + r'\.)+' + _LABEL + r'$')
_IPV4_RE = re.compile(r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$')
_PATH_SEG_RE = re.compile(r'^[a-z0-9._~-]+$')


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
            key = (website.synerixis_chat_widget_key or '').strip()
            if key and not WIDGET_KEY_RE.match(key):
                raise ValidationError(_(
                    "The Synerixis widget key may only contain letters, digits, '.', '_' and '-', "
                    "and must be 8 to 256 characters long. Paste only the widget key, "
                    "not a store key or a password."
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
        key = (website.synerixis_chat_widget_key or '').strip()
        if not website.synerixis_chat_enabled or not key or not WIDGET_KEY_RE.match(key):
            return False
        shop = website.synerixis_chat_shop_identity()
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
