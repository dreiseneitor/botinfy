# -*- coding: utf-8 -*-
import requests
import json
import logging
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class WebhookConfig(models.Model):
    _name = 'acrux.chat.webhook.config'
    _description = 'Webhook Configuration for n8n'

    name = fields.Char('Name', required=True)
    webhook_url = fields.Char('https://hetzner-n8n.botinfy.com/webhook/colnet', required=True, help='URL del webhook de n8n')
    is_active = fields.Boolean('Active', default=True)
    connector_id = fields.Many2one('acrux.chat.connector', 'Connector', required=True)
    timeout = fields.Integer('Timeout (seconds)', default=30)
    retry_attempts = fields.Integer('Retry Attempts', default=3)
    include_message_data = fields.Boolean('Include Message Data', default=True)
    include_conversation_data = fields.Boolean('Include Conversation Data', default=True)
    include_attachment_data = fields.Boolean('Include Attachment Data', default=True)
    custom_headers = fields.Text('Custom Headers (JSON)', help='Headers personalizados en formato JSON')
    last_success = fields.Datetime('Last Success')
    last_error = fields.Datetime('Last Error')
    error_message = fields.Text('Last Error Message')
    success_count = fields.Integer('Success Count', default=0)
    error_count = fields.Integer('Error Count', default=0)

    @api.constrains('webhook_url')
    def _check_webhook_url(self):
        for record in self:
            if record.webhook_url and not record.webhook_url.startswith(('http://', 'https://')):
                raise ValidationError(_('La URL del webhook debe comenzar con http:// o https://'))

    @api.constrains('custom_headers')
    def _check_custom_headers(self):
        for record in self:
            if record.custom_headers:
                try:
                    json.loads(record.custom_headers)
                except json.JSONDecodeError:
                    raise ValidationError(_('Los headers personalizados deben estar en formato JSON válido'))

    def send_webhook(self, message_data):
        """Envía los datos del mensaje al webhook de n8n"""
        self.ensure_one()
        
        if not self.is_active or not self.webhook_url:
            return False

        try:
            # Preparar los datos del webhook
            webhook_data = self._prepare_webhook_data(message_data)
            
            # Preparar headers
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': 'Odoo-WhatsApp-Connector'
            }
            
            # Agregar headers personalizados si existen
            if self.custom_headers:
                try:
                    custom_headers = json.loads(self.custom_headers)
                    headers.update(custom_headers)
                except json.JSONDecodeError:
                    _logger.warning(f"Error al parsear headers personalizados para webhook {self.name}")

            # Enviar webhook con reintentos
            for attempt in range(self.retry_attempts):
                try:
                    response = requests.post(
                        self.webhook_url,
                        json=webhook_data,
                        headers=headers,
                        timeout=self.timeout
                    )
                    
                    if response.status_code in [200, 201, 202]:
                        # Éxito
                        self.write({
                            'last_success': fields.Datetime.now(),
                            'success_count': self.success_count + 1,
                            'error_message': False
                        })
                        _logger.info(f"Webhook enviado exitosamente a {self.webhook_url}")
                        return True
                    else:
                        _logger.warning(f"Webhook falló con código {response.status_code}: {response.text}")
                        
                except requests.exceptions.RequestException as e:
                    _logger.warning(f"Error en intento {attempt + 1} de webhook {self.name}: {str(e)}")
                    if attempt == self.retry_attempts - 1:
                        raise e
                    else:
                        import time
                        time.sleep(2 ** attempt)  # Backoff exponencial

        except Exception as e:
            # Error final
            self.write({
                'last_error': fields.Datetime.now(),
                'error_count': self.error_count + 1,
                'error_message': str(e)
            })
            _logger.error(f"Error al enviar webhook {self.name}: {str(e)}")
            return False

    def _prepare_webhook_data(self, message_data):
        """Prepara los datos que se enviarán al webhook"""
        webhook_data = {
            'event_type': 'message_received',
            'timestamp': fields.Datetime.now().isoformat(),
            'connector_id': self.connector_id.id,
            'connector_name': self.connector_id.name,
        }

        if self.include_message_data:
            webhook_data['message'] = {
                'id': message_data.get('id'),
                'text': message_data.get('text'),
                'ttype': message_data.get('ttype'),
                'from_me': message_data.get('from_me'),
                'date_message': message_data.get('date_message'),
                'msgid': message_data.get('msgid'),
                'contact_name': message_data.get('contact_name'),
                'contact_number': message_data.get('contact_number'),
            }

        if self.include_conversation_data and message_data.get('contact_id'):
            conversation = self.env['acrux.chat.conversation'].browse(message_data['contact_id'])
            webhook_data['conversation'] = {
                'id': conversation.id,
                'name': conversation.name,
                'number': conversation.number,
                'number_format': conversation.number_format,
                'status': conversation.status,
                'agent_id': conversation.agent_id.id if conversation.agent_id else None,
                'agent_name': conversation.agent_id.name if conversation.agent_id else None,
                'res_partner_id': conversation.res_partner_id.id if conversation.res_partner_id else None,
                'res_partner_name': conversation.res_partner_id.name if conversation.res_partner_id else None,
            }

        if self.include_attachment_data and message_data.get('res_id') and message_data.get('res_model') == 'ir.attachment':
            attachment = self.env['ir.attachment'].browse(message_data['res_id'])
            webhook_data['attachment'] = {
                'id': attachment.id,
                'name': attachment.name,
                'mimetype': attachment.mimetype,
                'file_size': attachment.file_size,
                'url': attachment.url if attachment.url else None,
            }

        return webhook_data

    def test_webhook(self):
        """Prueba el webhook con datos de ejemplo"""
        self.ensure_one()
        
        test_data = {
            'id': 999999,
            'text': 'Mensaje de prueba',
            'ttype': 'text',
            'from_me': False,
            'date_message': fields.Datetime.now(),
            'msgid': 'test_msg_123',
            'contact_name': 'Usuario de Prueba',
            'contact_number': '+1234567890',
            'contact_id': 1,
        }
        
        return self.send_webhook(test_data)
