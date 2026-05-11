from pyngrok import ngrok

# Abre un túnel HTTP al puerto 8000
public_url = ngrok.connect(8000)
print(f"Túnel activo en: {public_url}")
input("Presiona Enter para cerrar el túnel...")