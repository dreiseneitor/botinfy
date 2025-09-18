# -*- coding: utf-8 -*-
from odoo import models
import traceback
import logging
_logger = logging.getLogger(__name__)


class WorkQueue(models.Model):
    _inherit = 'acrux.chat.work.queue'

    def job_postcommit(self, message_id, parse_data):
        out = super().job_postcommit(message_id, parse_data)
        if message_id and message_id.contact_id.status != 'current':
            rollback = False
            try:
                messages = self.env['acrux.chat.bot']._bot_get(message_id)
                rollback = bool(messages)
                for mess in messages:
                    self.env.cr.commit()  # commit time, para rollback de send_message ?
                    message_id.contact_id.send_message(mess, check_access=False)
                if message_id.contact_id.status == 'done':
                    # When BOT change status to 'done'
                    if messages:  # commit de send_message ?
                        self.env.cr.commit()
                    message_id.contact_id.release_conversation()
                elif message_id.contact_id.status == 'current':
                    # When BOT change status to 'current'. Agent required !
                    if messages:  # commit de send_message ?
                        self.env.cr.commit()
                    if message_id.contact_id.agent_id:
                        message_id.contact_id.tmp_agent_id = message_id.contact_id.agent_id.id
                        message_id.contact_id.delegate_conversation()
            except Exception as e:
                msg = "BOT error: rollback=%s - %s - %s" % (rollback, message_id, message_id.contact_id)
                _logger.warning(msg)
                if rollback:
                    self.env.cr.rollback()
                _logger.exception(e)
                self.env['acrux.chat.bot.log'].sudo().create({
                    'conversation_id': message_id.contact_id.id,
                    'text': message_id.text,
                    'bot_log': '%s\n%s' % (msg, traceback.format_exc()),
                })
        return out
