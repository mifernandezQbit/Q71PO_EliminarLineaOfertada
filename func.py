import io
import json
import logging
import requests

from fdk import response

def handler(ctx, data: io.BytesIO = None):
    try:
        cfg = ctx.Config()
        url = cfg["urlLogin"]
        params = json.loads(data.getvalue())

    except (Exception, ValueError) as ex:
        logging.getLogger().info('error parsing json payload: ' + str(ex))

    respuesta   = sendQuery(params, url)
    respJson    = respuesta.json()
    if (respuesta.status_code == 444):
        respJson = {
            "success"         : False,
            "rowset"          : None,
            "tokenExpirado"   : True,
            "data"            : None,
            "errorJde"        : True,
            "errorsList"      : []
        }
    else:
        respJson    = procesarRespuesta(respJson)
    return response.Response(
        ctx, response_data=json.dumps(respJson),
        headers={"Content-Type": "application/json"}
    )

def sendQuery(params, urlOrc):
    url = urlOrc + '/v3/orchestrator/Q71PO_ORCH_EliminarLineaOfertada'
    try:
        authData= params
        resp    = requests.post(url, json= authData)
    except Exception as e:
        logging.getLogger().info('**Q71PO_EliminarLineaOfertada - Error')
        logging.getLogger().info(e)
        resp = "Falló: " + str(e)
    return resp

def procesarRespuesta(respuesta):
    try:
        resultado = {}
        if ((isinstance(respuesta,dict) and 'jde__status' in respuesta) and (respuesta['jde__status']).strip() != "ERROR"):
                resultado = {
                    "success"         : True,
                    "rowset"          : respuesta["rowset"],
                    "data"            : None,
                    "tokenExpirado"   : False,
                    "errorJde"        : False,
                    "errorsList"      : None
                }
        else:
            resultado =  {
                "success"         : False,
                "rowset"          : None,
                "data"            : None,
                "tokenExpirado"   : False,
                "errorJde"        : True,
                "errorsList"      : procesarErrores(respuesta)
            }
    except Exception as e:
        logging.getLogger().info('** error procesarRespuesta: ' + str(e))
    
    return resultado

def extraerErrores(respuesta):
    errorsList = []
    infoMessage = respuesta
    logging.getLogger().info('**** extraerErrores ****')
    logging.getLogger().info('continuedOnError' in respuesta)
    logging.getLogger().info(respuesta)
    # Verificar que respuesta en un diccionario y contiene la clave 'continuedOnError'
    if isinstance(respuesta, dict) and 'continuedOnError' in respuesta:
        infoMessage = respuesta['continuedOnError']
        logging.getLogger().info(infoMessage)

    # Verificar que el JSON es un diccionario y contiene la clave 'message'
    elif isinstance(respuesta, dict) and 'message' in respuesta:
        infoMessage = respuesta["message"]
        
    if infoMessage:
        # Verificar que 'infoMessage' es un diccionario
        logging.getLogger().info(type(infoMessage))
        # Si es un str JSON, convertirlo a dict
        if isinstance(infoMessage, str):
            try:
                infoMessage = json.loads(infoMessage)
                logging.getLogger().info('infoMessage convertido a dict')
            except json.JSONDecodeError:
                logging.getLogger().info('No se pudo convertir infoMessage a dict')
        elif isinstance(infoMessage, list):
            # Recorrer cada objeto de la lista presente en continuedOnError
            for objError in infoMessage:
                if (isinstance(objError,dict) and 'message' in objError):
                    objMessage = objError['message']
                    logging.getLogger().info(f'Procesando error: {objMessage}')
                    errorsList.extend(extraerErrores(objMessage))  # Extraer errores de cada mensaje

        if isinstance(infoMessage, dict):
            # Recorrer todas las claves de infoMessage
            for key, value in infoMessage.items():
                logging.getLogger().info(key)
                logging.getLogger().info(value)
                # Verificar si la clave actual tiene como valor un diccionario y contiene a su vez "JAS Response"
                if isinstance(value, dict) and "JAS Response" in value:
                    jasResponse = value['JAS Response']
                    
                    # Recorrer todas las claves dentro de 'JAS Response'
                    for keyInJasResponse, valueInJasResponse in jasResponse.items():
                        # Verificar si contiene la clave 'errors' y es un diccionario
                        if isinstance(valueInJasResponse, dict) and "errors" in valueInJasResponse:
                            errors = valueInJasResponse["errors"]
                            logging.getLogger().info(errors)
                            # Verificar si "errors" es una lista y tiene elementos
                            if isinstance(errors, list) and errors:
                                # Recorrer cada error dentro de la lista
                                for error in errors:
                                    logging.getLogger().info(error)
                                    if isinstance(error, dict):
                                        # Crear un diccionario con las claves 'code', 'title' y 'desc'
                                        errorInfo = {
                                            "code": error.get("CODE", '0000'),
                                            "title": error.get("TITLE", 'ERROR INESPERADO'),
                                            "desc": error.get("DESC", 'Descripción no disponible')
                                        }
                                        # Agregar el error a la lista de errores
                                        errorsList.append(errorInfo)
                                        logging.getLogger().info('**** Error List ****')
                                        logging.getLogger().info(errorsList)
                elif isinstance(value, dict) and "message" in value:
                    logging.getLogger().info('-ELIF-')
                    logging.getLogger().info(value)
                    errorsList.extend(extraerErrores(value))
        else:
            if not errorsList:
                infoError = {
                    "code": '0000',
                    "title": 'Error',
                    "desc": infoMessage
                }
                # Agregar el diccionario a la lista de errores
                errorsList.append(infoError)
    return errorsList

def oldextraerErrores(respuesta):
    errorsList = []
    
    # Verificar que el JSON es un diccionario y contiene la clave 'message'
    if isinstance(respuesta, dict) and 'message' in respuesta:
        infoMessage = respuesta["message"]
        
        # Verificar que 'infoMessage' es un diccionario
        if isinstance(infoMessage, dict):
            # Recorrer todas las claves de infoMessage
            for key, value in infoMessage.items():
                # Verificar si la clave actual tiene como valor un diccionario y contiene a su vez "JAS Response"
                if isinstance(value, dict) and "JAS Response" in value:
                    jasResponse = value['JAS Response']
                    
                    # Recorrer todas las claves dentro de 'JAS Response'
                    for keyInJasResponse, valueInJasResponse in jasResponse.items():
                        # Verificar si contiene la clave 'errors' y es un diccionario
                        if isinstance(valueInJasResponse, dict) and "errors" in valueInJasResponse:
                            errors = valueInJasResponse["errors"]
                            
                            # Verificar si "errors" es una lista y tiene elementos
                            if isinstance(errors, list) and errors:
                                # Recorrer cada error dentro de la lista
                                for error in errors:
                                    if isinstance(error, dict):
                                        # Crear un diccionario con las claves 'code', 'title' y 'desc'
                                        errorInfo = {
                                            "code": error.get("CODE", '000'),
                                            "title": error.get("TITLE", 'ERROR INESPERADO'),
                                            "desc": error.get("DESC", 'Descripción no disponible')
                                        }
                                        # Agregar el error a la lista de errores
                                        errorsList.append(errorInfo)
                                        logging.getLogger().info('**** Error List ****')
                                        logging.getLogger().info(errorsList)
                elif isinstance(value, dict) and "message" in value:
                    errorsList.extend(extraerErrores(value))
        else:
            infoError = {
                "code": '0000',
                "title": 'Error',
                "desc": infoMessage
            }
            # Agregar el diccionario a la lista de errores
            errorsList.append(infoError)
    return errorsList

## Función para revisar los errores que retornó la orquestación y normalizarlos en una lista única
def procesarErrores(respuesta):
    errorsList  = extraerErrores(respuesta)
    logging.getLogger().info(errorsList)
    return errorsList