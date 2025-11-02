"""
MIT License

Copyright (c) 2025 Jobin Rezai

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


import uvicorn
import json
import sys
from fastapi import FastAPI, Request, status, HTTPException
from pydantic import BaseModel
from request_handler import PostgreSQLRequestHandler, PurposeServerResponse
from typing import Dict, Optional, Any
from pathlib import Path
from config_handler import ConfigHandler



app = FastAPI()


class StandardFields(BaseModel):
    license_key: str    # Required
    vn_name: Optional[str] = None   # Optional
    episode: Optional[str] = None   # Optional
    vn_data: Optional[Dict[str, Any]] = None  # Optional
    
class RedeemFields(BaseModel):
    transaction_id: str    # Required
    vn_name: str    # Required
    license_key: Optional[str] = None   # Optional
    

@app.post("/verify")
async def verify_license(data: StandardFields):

    """
    Check if the given license key is active, legitimate, and tied
    to the given package name.

    This method is called from the client.

    Arguments:

    - data: this dict will contain at least two keys:
    LicenseKey and VisualNovelName

    Other keys might be included, depending on whether it's an initial
    license verification (when the Play button is clicked) or whether
    it's a remote request from within a visual novel's script. The latter
    will contain more keys.
    """

#    remote_command = data.remote_command
    
    purpose = PurposeServerResponse.REGULAR_LICENSE_LOOKUP
       
    data_for_db = {"VisualNovelData": data.vn_data,
                   "VisualNovelName": data.vn_name,
                   "LicenseKey": data.license_key,
                   "Purpose": purpose,
                   "Episode": data.episode}


    db_handler = PostgreSQLRequestHandler()
    result = db_handler.db_verify_license(data=data_for_db, purpose=purpose)

    return result
    
    
@app.post("/remote_save")
async def remote_save(data: StandardFields):

    """
    Check if the given license key is active, legitimate, and tied
    to the given package name.

    This method is called from the client.

    Arguments:

    - data: this dict will contain at least two keys:
    LicenseKey and VisualNovelName

    Other keys might be included, depending on whether it's an initial
    license verification (when the Play button is clicked) or whether
    it's a remote request from within a visual novel's script. The latter
    will contain more keys.
    """

#    remote_command = data.remote_command
    
    purpose = PurposeServerResponse.SAVE_VN_DATA
       
    data_for_db = {"VisualNovelData": data.vn_data,
                   "VisualNovelName": data.vn_name,
                   "LicenseKey": data.license_key,
                   "Purpose": purpose,
                   "Episode": data.episode}


    db_handler = PostgreSQLRequestHandler()
    result = db_handler.db_verify_license(data=data_for_db, purpose=purpose)

    return result
    
    
@app.post("/remote_get")
async def remote_get(data: StandardFields):

    """
    Check if the given license key is active, legitimate, and tied
    to the given visual novel.

    This method is called from the client.

    Arguments:

    - data: this dict will contain at least two keys:
    LicenseKey and VisualNovelName

    Other keys might be included, depending on whether it's an initial
    license verification (when the Play button is clicked) or whether
    it's a remote request from within a visual novel's script. The latter
    will contain more keys.
    """

#    remote_command = data.remote_command
    
    purpose = PurposeServerResponse.GET_VN_DATA
       
    data_for_db = {"VisualNovelData": data.vn_data,
                   "VisualNovelName": data.vn_name,
                   "LicenseKey": data.license_key,
                   "Purpose": purpose,
                   "Episode": data.episode}


    db_handler = PostgreSQLRequestHandler()
    result = db_handler.db_verify_license(data=data_for_db, purpose=purpose)

    return result

@app.post("/redeem_process")
async def redeem_process(data: RedeemFields):
    """
    First time payment (no existing license key)
    ======
    Generate a new license key and return the new license key to the caller
    if no license key has been provided. Then update the payment row
    based on the given transaction ID to reflect the key_id of the new license
    key.
    
    Subsequent payments (existing license key):
    ======
    If a license key has been provided, update the payment row based on the
    transaction ID to reflect the key_id of the given license key.
    """
       
    data_for_db = {"vn_name": data.vn_name,
                   "license_key": data.license_key,
                   "transaction_id": data.transaction_id}


    db_handler = PostgreSQLRequestHandler()
    result = db_handler.db_redeem_or_update_license_key(data=data_for_db)

    return result
    
@app.post("/kofi_webhook")
async def kofi_payment_notification(request: Request):
    """
    Handle a payment notification webhook from Ko-fi.
    """
    
    form = await request.form()
    
    data = form.get("data")
    
    try:
        payload = json.loads(data)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in 'data' field")    
  
    
    # Only subscription payments are supported by LVNAuthWeb.
    payment_type = payload.get("type")
    if payment_type != "Subscription":
        print(f"Unsupported payment type from Ko-fi: {payment_type}")
        return status.HTTP_422_UNPROCESSABLE_ENTITY
    
    else:
        
        db_handler = PostgreSQLRequestHandler()
        result = db_handler.db_on_kofi_payment_received(data=payload)
    
        if result == "ok":
            return status.HTTP_200_OK
        else:
            return status.HTTP_422_UNPROCESSABLE_ENTITY
    

if __name__ == "__main__":

    try:
    
        cert_pem_file = "cert.pem"
        cert_key_file = "cert.key"
        
        # Get the host address and port number from the config file.
        config_reader = ConfigHandler()
        host_and_port = config_reader._get_web_server_info()
        if not host_and_port:
            print("Error: could not retrieve the host address and port number from the config file.\nCheck if the file exists and is in the correct format.")
        
        # Record the web server host address and port number.
        host, port = host_and_port
        
        # Get the database credentials from the config file.
        db_host, db_port, dbname, db_user, db_password =\
            config_reader._get_db_connection_credentials()
    
        # Don't allow a blank password to be used.
        if not db_password:
            print("*" * 50)
            print("Error: a blank database password cannot be used. Run dbshell.py then use the command: dbconfig to create a new unique password.\nYour PostgreSQL instance will need to have the password changed too, separately from dbconfig.")
            print("Exiting...")
            print("*" * 50)
            sys.exit(1)
    
        # Set the db connection info for the class so it can be accessed
        # from any instance.
        PostgreSQLRequestHandler.db_info = \
            fr"host={db_host} port={db_port} dbname={dbname} user={db_user} password={db_password}"
        
        # Get the path of the current file (with no file name), so we can
        # let the user know which path the certificate files need to be in.
        script_path = Path(__file__).resolve().parent
    
        # Attempt to start the web server.
        uvicorn.run(app,
                    host=host,
                    port=int(port),
                    reload=False,
                    ssl_certfile=cert_pem_file,
                    ssl_keyfile=cert_key_file)
        
    except FileNotFoundError:
        pem_file = Path(cert_pem_file)
        key_file = Path(cert_key_file)
        
        if not pem_file.is_file() and not key_file.is_file():
            print(f"Error: SSL certificate files '{pem_file}' and '{key_file}' were not found. Those two files are expected to be in: {script_path}")
        
        elif not pem_file.is_file():    
            print(f"Error: SSL certificate file '{cert_pem_file}' was not found. That file is expected to be in: {script_path}")
            
        elif not key_file.is_file():    
            print(f"Error: SSL certificate file '{cert_key_file}' was not found. That file is expected to be in: {script_path}")
