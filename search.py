#while True:
#    text: str = input("Confirmation: ").strip().lower()
#    if translation.get(text) is not None:
#        print("Proceeding")
#        break
#    print("Invalid input")
while((text:={"n":"no","a":"all","y":"yes"}.get(i:=input("Confirmation: ").lower().strip()))==None)or(print("Proceeding" if text != "no" else "Exiting")):print(f"invalid input: {i}")



