# Configuración de Webhooks para n8n

Este módulo ha sido extendido para incluir funcionalidad de webhooks que permite enviar automáticamente los mensajes recibidos a un servidor de n8n para procesamiento adicional.

## Características

- **Envío automático de mensajes**: Los mensajes recibidos se envían automáticamente a los webhooks configurados
- **Configuración flexible**: Múltiples webhooks por conector con diferentes configuraciones
- **Reintentos automáticos**: Sistema de reintentos con backoff exponencial
- **Headers personalizados**: Soporte para headers personalizados en formato JSON
- **Estadísticas**: Seguimiento de éxitos y errores
- **Filtros de datos**: Control sobre qué datos incluir en el webhook

## Configuración

### 1. Acceder a la configuración

1. Ve a **Configuración > ChatRoom > Webhooks**
2. Crea una nueva configuración de webhook

### 2. Configurar el webhook

- **Nombre**: Nombre descriptivo para el webhook
- **Conector**: Selecciona el conector de WhatsApp
- **URL del Webhook**: URL completa del webhook de n8n
- **Activo**: Marca para activar/desactivar el webhook
- **Timeout**: Tiempo de espera en segundos (por defecto: 30)
- **Intentos de Reintento**: Número de reintentos en caso de error (por defecto: 3)

### 3. Configurar datos a incluir

- **Incluir Datos del Mensaje**: Información básica del mensaje (texto, tipo, fecha, etc.)
- **Incluir Datos de Conversación**: Información de la conversación (cliente, agente, estado, etc.)
- **Incluir Datos de Adjuntos**: Información de archivos adjuntos

### 4. Headers personalizados (opcional)

Puedes agregar headers personalizados en formato JSON:

```json
{
    "Authorization": "Bearer tu-token-aqui",
    "X-Custom-Header": "valor-personalizado"
}
```

## Formato de datos enviados

El webhook recibirá un JSON con la siguiente estructura:

```json
{
    "event_type": "message_received",
    "timestamp": "2024-01-01T12:00:00.000Z",
    "connector_id": 1,
    "connector_name": "Mi Conector WhatsApp",
    "message": {
        "id": 123,
        "text": "Hola, ¿cómo estás?",
        "ttype": "text",
        "from_me": false,
        "date_message": "2024-01-01T12:00:00.000Z",
        "msgid": "msg_123456",
        "contact_name": "Juan Pérez",
        "contact_number": "+1234567890"
    },
    "conversation": {
        "id": 456,
        "name": "Juan Pérez",
        "number": "+1234567890",
        "number_format": "+1 234 567 890",
        "status": "new",
        "agent_id": null,
        "agent_name": null,
        "res_partner_id": 789,
        "res_partner_name": "Juan Pérez"
    },
    "attachment": {
        "id": 101,
        "name": "imagen.jpg",
        "mimetype": "image/jpeg",
        "file_size": 1024000,
        "url": "https://tu-servidor.com/web/chatresource/101/abc123"
    }
}
```

## Configuración en n8n

### 1. Crear un nodo Webhook

1. En n8n, crea un nuevo workflow
2. Agrega un nodo **Webhook**
3. Configura la URL del webhook (debe coincidir con la configurada en Odoo)
4. Establece el método HTTP como **POST**

### 2. Procesar los datos

El nodo webhook recibirá los datos en el campo `body` del input. Puedes acceder a los datos usando:

- `{{ $json.message.text }}` - Texto del mensaje
- `{{ $json.conversation.name }}` - Nombre del contacto
- `{{ $json.conversation.number }}` - Número de teléfono
- `{{ $json.attachment.url }}` - URL del adjunto (si existe)

### 3. Ejemplo de workflow

```json
{
    "nodes": [
        {
            "name": "Webhook",
            "type": "n8n-nodes-base.webhook",
            "parameters": {
                "path": "whatsapp-messages",
                "httpMethod": "POST"
            }
        },
        {
            "name": "Procesar Mensaje",
            "type": "n8n-nodes-base.function",
            "parameters": {
                "functionCode": "// Procesar el mensaje recibido\nconst message = $input.first().json.message;\nconst conversation = $input.first().json.conversation;\n\n// Tu lógica de procesamiento aquí\nconsole.log('Mensaje recibido:', message.text);\nconsole.log('De:', conversation.name);\n\nreturn $input.first().json;"
            }
        }
    ]
}
```

## Pruebas

### 1. Probar el webhook

1. Ve a la configuración del webhook
2. Haz clic en el botón **Probar Webhook**
3. Verifica que el webhook reciba los datos de prueba

### 2. Verificar estadísticas

- **Último Éxito**: Fecha y hora del último envío exitoso
- **Último Error**: Fecha y hora del último error
- **Contador de Éxitos**: Número total de envíos exitosos
- **Contador de Errores**: Número total de errores

## Solución de problemas

### Errores comunes

1. **Error de conexión**: Verifica que la URL del webhook sea correcta y accesible
2. **Error de autenticación**: Verifica los headers personalizados
3. **Timeout**: Aumenta el valor de timeout si el servidor de n8n es lento
4. **Errores de reintento**: Verifica los logs de n8n para identificar el problema

### Logs

Los errores se registran en los logs de Odoo. Busca mensajes que contengan "Error al enviar webhook" para más detalles.

## Limitaciones

- Los webhooks solo se envían para mensajes **recibidos** (no enviados por el sistema)
- El envío es asíncrono y no bloquea el procesamiento normal de mensajes
- Los errores de webhook no afectan el funcionamiento normal del sistema
- Se requiere que el servidor de n8n esté accesible desde Odoo

## Soporte

Para soporte técnico o preguntas sobre esta funcionalidad, contacta al equipo de desarrollo.
