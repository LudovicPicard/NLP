
import os
import sys
from pyngrok import ngrok, conf

def start_tunnel():
    # Hardcoded authtoken and domain provided by the user
    authtoken = "3AqdJXATpDufDQHGW5UGdCqe1Ml_6CuuswgVBWJAyp5ZxTtLz"
    domain = "woolstapling-michell-luetically.ngrok-free.dev"
    
    if not authtoken:
        print("\n" + "="*50)
        print("ERREUR : NGROK_AUTHTOKEN non trouvé.")
        print("Veuillez créer un compte gratuit sur https://ngrok.com/")
        print("Puis récupérez votre token ici : https://dashboard.ngrok.com/get-started/your-authtoken")
        print("\nLancez le script comme ceci :")
        print("  set NGROK_AUTHTOKEN=votre_token_ici")
        print("  python run_tunnel.py")
        print("="*50 + "\n")
        return

    try:
        # Set the authtoken
        ngrok.set_auth_token(authtoken)
        
        # Open a HTTP tunnel on port 5000 with custom domain
        print(f"Ouverture du tunnel ngrok sur le port 5000 avec le domaine {domain}...")
        public_url = ngrok.connect(5000, domain=domain).public_url
        
        print("\n" + "*"*50)
        print(f"L'application est accessible publiquement à l'adresse :")
        print(f"  {public_url}")
        print("*"*50 + "\n")
        print("Laissez ce script tourner pour maintenir le tunnel ouvert.")
        print("Appuyez sur Ctrl+C pour arrêter le tunnel.")
        
        # Keep the script running
        ngrok_process = ngrok.get_ngrok_process()
        ngrok_process.proc.wait()
        
    except KeyboardInterrupt:
        print("\nArrêt du tunnel...")
        ngrok.kill()
    except Exception as e:
        print(f"\nUne erreur est survenue : {e}")

if __name__ == "__main__":
    start_tunnel()
