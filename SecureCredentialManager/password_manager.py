import os
import json
import getpass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.exceptions import InvalidTag
# print("Cryptography library imported successfully.")
# print("AESGCM and Scrypt modules are available for use.")


def derive_key(master_password, salt):
    kdf = Scrypt(
        salt=salt,
        length=32,
        n=2**14,
        r=8,
        p=1
    )

    key = kdf.derive(master_password.encode())
    return key

def create_vault(master_password):
    salt = os.urandom(16)
    key = derive_key(master_password, salt)
    credentials = []
    return salt, key, credentials

def encrypt_vault(key, credentials):
    nonce = os.urandom(12)
    data = json.dumps(credentials).encode()
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, data, None)
    return nonce, ciphertext

def decrypt_vault(key, nonce, ciphertext):
    aesgcm = AESGCM(key)
    data = aesgcm.decrypt(nonce, ciphertext, None)
    credentials = json.loads(data.decode())
    return credentials

def save_vault(salt, nonce, ciphertext):
    vault_data = {
        "salt": salt.hex(),
        "nonce": nonce.hex(),
        "ciphertext": ciphertext.hex()

    }
    with open("vault.txt", "w") as file:
        json.dump(vault_data, file)

def load_vault():
    with open("vault.txt", "r") as file:
        vault_data = json.load(file)
    salt = bytes.fromhex(vault_data["salt"])
    nonce = bytes.fromhex(vault_data["nonce"])
    ciphertext = bytes.fromhex(vault_data["ciphertext"])
    return salt, nonce, ciphertext

def add_credential(credentials):
    service = input("Enter the service name: ")
    username = input("Enter the username: ")
    password = getpass.getpass("Enter the password: ")
    credential = {
        "service": service,
        "username": username,
        "password": password
    }
    credentials.append(credential)
    #print("Credential successfully added!")

def view_credentials(credentials):
    if not credentials:
        print("No credentials stored.")
        return
    for index, credential in enumerate(credentials, start=1):
        print(f"{index}. Service: {credential['service']}")
        print("Username: ", credential["username"])
        print("------------------")

def delete_credential(credentials):
    if not credentials:
        print("No credentials to delete.")
        return False
    view_credentials(credentials)
    try:
        choice = int(input("Enter the number of the credential to delete: "))
    except ValueError:
        print("Please enter a valid number.")
        return False
    
    if 1 <= choice <= len(credentials):
        deleted = credentials.pop(choice -1)
        print("Credential successfully deleted:", deleted["service"])
        return True
    else:
        print("Invalid selection.")
        return False


def main():
    if os.path.exists("vault.txt"):
        print("Existing vault found.")

        salt, nonce, ciphertext = load_vault()
        master_password = getpass.getpass("Enter master password: ")
        key = derive_key(master_password, salt)
        try:
            credentials = decrypt_vault(key, nonce, ciphertext)
            print("Vault successfully unlocked!")
        except InvalidTag:
            print("Incorrect master password or corrupted vault.")
            return
    else:
        print("No vault found. Creating a new vault.")
        master_password = getpass.getpass("Create master password: ")
        salt, key, credentials = create_vault(master_password)
        nonce, ciphertext = encrypt_vault(key, credentials)
        save_vault(salt, nonce, ciphertext)
        print("New vault successfully created!")
    while True:
        print("\n -- Secure Employee Credential Manager ---")
        print("1. Add Credential")
        print("2. View Credentials")
        print("3. Delete Credential")
        print("4. Exit")

        choice = input("Enter your choice: ")
        #print("DEBUG:", repr(choice))  # Debugging line to check the input value
        if choice == "1":
            add_credential(credentials)
            nonce, ciphertext = encrypt_vault(key, credentials)
            save_vault(salt, nonce, ciphertext)
            print("Credential successfully added!")

        elif choice == "2":
            view_credentials(credentials)

        elif choice == "3":
            if delete_credential(credentials):
               nonce, ciphertext = encrypt_vault(key, credentials)
               save_vault(salt, nonce, ciphertext)
               print("Vault updated and encrypted successfully!")

        elif choice == "4":
            print("Exiting the credential manager.")
            break
        else:
            print("Invalid choice. Please try again.")
main()