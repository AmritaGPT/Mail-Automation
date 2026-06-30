import os
import msal
from typing import Callable, Tuple
import config

SCOPES = ["https://outlook.office.com/IMAP.AccessAsUser.All"]

def get_msal_app(client_id: str, tenant_id: str, cache_file: str) -> Tuple[msal.PublicClientApplication, Callable[[], None]]:
    """
    Initializes a PublicClientApplication with a file-based persistent token cache.
    Returns the app object and a callback to save the cache if modified.
    """
    authority = f"https://login.microsoftonline.com/{tenant_id}"
    cache = msal.SerializableTokenCache()
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r") as f:
                cache.deserialize(f.read())
        except Exception as e:
            print(f"Warning: Failed to deserialize token cache: {e}")
            
    def save_cache():
        if cache.has_state_changed:
            try:
                with open(cache_file, "w") as f:
                    f.write(cache.serialize())
            except Exception as e:
                print(f"Error saving token cache to {cache_file}: {e}")
                
    app = msal.PublicClientApplication(client_id, authority=authority, token_cache=cache)
    return app, save_cache

def get_access_token() -> str:
    """
    Attempts to retrieve a valid access token silently from cache.
    If no valid token is found, triggers an interactive Device Code Flow
    to prompt the user to log in via browser.
    """
    app, save_cache = get_msal_app(
        client_id=config.CLIENT_ID,
        tenant_id=config.TENANT_ID,
        cache_file=config.TOKEN_CACHE_FILE
    )
    
    # Try to load existing accounts from cache and retrieve token silently
    accounts = app.get_accounts()
    if accounts:
        # Choose the first account
        account = accounts[0]
        print(f"Attempting silent token renewal for user: {account.get('username')}...")
        result = app.acquire_token_silent(scopes=SCOPES, account=account)
        if result and "access_token" in result:
            save_cache()
            return result["access_token"]
        print("Silent token renewal failed. Re-authentication required.")
        
    # Silent token acquisition failed, initiate Device Code Flow
    print("\nInitiating Microsoft 365 OAuth2 Authentication (Device Code Flow)...")
    flow = app.initiate_device_flow(scopes=SCOPES)
    if "user_code" not in flow:
        raise RuntimeError(f"Could not initiate device authentication flow: {flow}")
        
    print("\n" + "="*80)
    print(flow["message"])
    print("="*80 + "\n")
    
    # Block and poll until the user signs in
    result = app.acquire_token_by_device_flow(flow)
    if "access_token" in result:
        save_cache()
        print("\nAuthentication successful!")
        return result["access_token"]
    else:
        error_msg = result.get("error_description", result.get("error", "Unknown OAuth error"))
        raise RuntimeError(f"Authentication failed: {error_msg}")
