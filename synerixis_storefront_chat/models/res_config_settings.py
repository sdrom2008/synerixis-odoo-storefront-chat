# Part of Synerixis Storefront Chat. License: LGPL-3.
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    synerixis_chat_enabled = fields.Boolean(
        related='website_id.synerixis_chat_enabled',
        readonly=False,
    )
    synerixis_chat_widget_key = fields.Char(
        related='website_id.synerixis_chat_widget_key',
        readonly=False,
    )
    synerixis_chat_shop = fields.Char(
        related='website_id.synerixis_chat_shop',
        readonly=False,
    )
