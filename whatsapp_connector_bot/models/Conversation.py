# -*- coding: utf-8 -*-
from odoo import models
import logging
_logger = logging.getLogger(__name__)
# from psycopg2 import errorcodes
# from psycopg2.extensions import TransactionRollbackError
# from time import sleep
# PG_CONCURRENCY_ERRORS_TO_RETRY:
# (errorcodes.LOCK_NOT_AVAILABLE, errorcodes.SERIALIZATION_FAILURE, errorcodes.DEADLOCK_DETECTED)


class AcruxChatConversation(models.Model):
    _inherit = 'acrux.chat.conversation'

    def get_to_current(self):
        out = super(AcruxChatConversation, self).get_to_current()
        self.env['acrux.chat.bot'].bot_clean(self.id)
        return out

    def search_partner_bot(self, domain=False):
        self.ensure_one()
        ResPartner = self.env['res.partner']
        if not domain:
            domain = [('company_id', 'in', [self.connector_id.company_id.id, False]),
                      ('conv_standard_numbers', 'like', self.number)]
        return ResPartner.search(domain)
