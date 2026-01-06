#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TELEGRAM MONITOR PRO MAX - V2 (CORREGIDO)
Soluciona el error 'asyncio.run() cannot be called from a running event loop'.
Gestión asíncrona completa y optimizada.
"""

import asyncio
import json
import os
import sys
import re
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from telethon import TelegramClient, events
import colorama
from colorama import Fore, Back, Style

# Intentar importar notificaciones de escritorio
try:
    from plyer import notification
    NOTIFICATIONS_AVAILABLE = True
except ImportError:
    NOTIFICATIONS_AVAILABLE = False

colorama.init(autoreset=True)

# Configuración de Logging (Para depuración silenciosa)
logging.basicConfig(
    filename='telegram_monitor_max.log',
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class TelegramMonitorMax:
    def __init__(self):
        self.config_file = 'config_max.json'
        self.client = None
        self.loop = asyncio.get_event_loop()
        self.executor = ThreadPoolExecutor(max_workers=3)
        self.regex_pattern = None
        self.target_chat_ids = []
        self.destination_entity = None
        
        self.config = self.load_config()

    def load_config(self):
        """Carga la configuración asegurando que existan todos los campos"""
        default_config = {
            "api_id": "",
            "api_hash": "",
            "phone": "",
            "destination_user": "", 
            "desktop_notify": True,
            "keywords": ["activo", "precio", "tasa", "usdt"],
            "groups": {} 
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    conf = json.load(f)
                    for key, val in default_config.items():
                        if key not in conf:
                            conf[key] = val
                    return conf
            except Exception as e:
                print(f"{Fore.RED}Error leyendo config: {e}")
                return default_config
        return default_config

    def save_config(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"{Fore.RED}Error guardando config: {e}")

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self, title):
        self.clear_screen()
        print(f"{Fore.CYAN}{Style.BRIGHT}")
        print("╔════════════════════════════════════════════════════╗")
        print(f"║ {title.center(50)} ║")
        print("╚════════════════════════════════════════════════════╝")
        print(f"{Style.RESET_ALL}")

    # ==========================================
    # GESTIÓN DE CONFIGURACIÓN (MENÚS ASÍNCRONOS CORREGIDOS)
    # ==========================================
    
    async def setup_credentials(self):
        while True:
            self.print_header("CONFIGURACIÓN DE CUENTA (SCRIPT)")
            print(f"{Fore.YELLOW}Esta es la cuenta que 'lee' los mensajes (Trabajo){Style.RESET_ALL}\n")
            
            print(f"1. API ID actual: {Fore.GREEN}{self.config['api_id'] if self.config['api_id'] else 'No configurado'}{Style.RESET_ALL}")
            print(f"2. API Hash actual: {Fore.GREEN}{'********' if self.config['api_hash'] else 'No configurado'}{Style.RESET_ALL}")
            print(f"3. Teléfono actual: {Fore.GREEN}{self.config['phone'] if self.config['phone'] else 'No configurado'}{Style.RESET_ALL}")
            print(f"\n{Fore.CYAN}M. Modificar todo{Style.RESET_ALL}")
            print(f"{Fore.CYAN}V. Volver{Style.RESET_ALL}")
            
            opt = input(f"\n{Fore.YELLOW}Opción: {Style.RESET_ALL}").upper()
            
            if opt == 'M':
                print(f"\n{Fore.WHITE}Ingresa los nuevos datos (Enter para cancelar):")
                new_id = input("API ID: ").strip()
                if not new_id: continue
                new_hash = input("API Hash: ").strip()
                new_phone = input("Teléfono (+Código...): ").strip()
                
                self.config["api_id"] = new_id
                self.config["api_hash"] = new_hash
                self.config["phone"] = new_phone
                self.save_config()
                print(f"{Fore.GREEN}¡Datos guardados!{Style.RESET_ALL}")
                await asyncio.sleep(1) # CORREGIDO: Uso correcto de await
            elif opt == 'V':
                break

    async def setup_destination(self):
        while True:
            self.print_header("DESTINATARIO DE NOTIFICACIONES")
            print(f"{Fore.YELLOW}¿A quién enviamos las alertas? (Tu cuenta personal){Style.RESET_ALL}\n")
            
            current = self.config['destination_user']
            status = f"{Fore.GREEN}{current}" if current else f"{Fore.RED}No configurado (Se enviarán a 'Mensajes Guardados')"
            
            print(f"Destino Actual: {status}{Style.RESET_ALL}")
            print(f"\n{Fore.WHITE}Instrucciones:")
            print("Ingresa tu username (ej: @JuanPerez) o tu número (+58...)")
            print("Si lo dejas vacío, el script enviará las alertas a 'Mensajes Guardados' de la cuenta del script.")
            
            print(f"\n{Fore.CYAN}1. Cambiar Destinatario")
            print(f"{Fore.CYAN}2. Borrar (Usar Mensajes Guardados)")
            print(f"{Fore.CYAN}V. Volver")
            
            opt = input(f"\n{Fore.YELLOW}Opción: {Style.RESET_ALL}").upper()
            
            if opt == '1':
                dest = input("\nNuevo usuario (con @) o teléfono: ").strip()
                if dest:
                    self.config["destination_user"] = dest
                    self.save_config()
                    print(f"{Fore.GREEN}✓ Destinatario actualizado a: {dest}{Style.RESET_ALL}")
                    await asyncio.sleep(1.5) # CORREGIDO
            elif opt == '2':
                self.config["destination_user"] = ""
                self.save_config()
                print(f"{Fore.YELLOW}✓ Configurado a 'Mensajes Guardados'{Style.RESET_ALL}")
                await asyncio.sleep(1.5) # CORREGIDO
            elif opt == 'V':
                break

    async def manage_groups_menu(self):
        while True:
            self.print_header("GESTIÓN DE GRUPOS")
            
            if not self.config["groups"]:
                print(f"{Fore.RED}No hay grupos configurados.{Style.RESET_ALL}")
            else:
                print(f"{Fore.WHITE}Grupos Monitoreados:{Style.RESET_ALL}")
                for i, (name, data) in enumerate(self.config["groups"].items(), 1):
                    status = f"{Fore.GREEN}Sincronizado" if data.get('id') else f"{Fore.YELLOW}Pendiente de ID"
                    print(f"{i}. {Style.BRIGHT}{name}{Style.RESET_ALL} [{status}]")

            print(f"\n{Fore.CYAN}A. Agregar Grupo")
            print(f"{Fore.CYAN}E. Eliminar Grupo")
            print(f"{Fore.CYAN}V. Volver")
            
            opt = input(f"\n{Fore.YELLOW}Opción: {Style.RESET_ALL}").upper()

            if opt == 'A':
                name = input("Nombre exacto (o parte del nombre): ").strip()
                if name:
                    self.config["groups"][name] = {"id": None}
                    self.save_config()
                    print(f"{Fore.GREEN}✓ Grupo '{name}' agregado.{Style.RESET_ALL}")
                    await asyncio.sleep(1) # CORREGIDO
            elif opt == 'E':
                name = input("Nombre del grupo a eliminar: ").strip()
                if name in self.config["groups"]:
                    del self.config["groups"][name]
                    self.save_config()
                    print(f"{Fore.RED}✗ Grupo eliminado.{Style.RESET_ALL}")
                    await asyncio.sleep(1) # CORREGIDO
            elif opt == 'V':
                break

    async def manage_keywords_menu(self):
        while True:
            self.print_header("PALABRAS CLAVE")
            
            kws = self.config['keywords']
            print(f"{Fore.WHITE}Palabras actuales ({len(kws)}):{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{', '.join(kws)}{Style.RESET_ALL}")
            
            print(f"\n{Fore.CYAN}A. Agregar Palabra")
            print(f"{Fore.CYAN}E. Eliminar Palabra")
            print(f"{Fore.CYAN}L. Limpiar Todo")
            print(f"{Fore.CYAN}V. Volver")
            
            opt = input(f"\n{Fore.YELLOW}Opción: {Style.RESET_ALL}").upper()
            
            if opt == 'A':
                kw = input("Nueva palabra: ").strip().lower()
                if kw and kw not in self.config["keywords"]:
                    self.config["keywords"].append(kw)
                    self.save_config()
            elif opt == 'E':
                kw = input("Palabra a eliminar: ").strip().lower()
                if kw in self.config["keywords"]:
                    self.config["keywords"].remove(kw)
                    self.save_config()
            elif opt == 'L':
                if input("¿Seguro? (s/n): ").lower() == 's':
                    self.config["keywords"] = []
                    self.save_config()
            elif opt == 'V':
                break

    # ==========================================
    # LÓGICA CORE (MOTOR)
    # ==========================================
    def compile_regex(self):
        if not self.config["keywords"]: return None
        escaped = [re.escape(k) for k in self.config["keywords"]]
        return re.compile(r'\b(' + '|'.join(escaped) + r')\b', re.IGNORECASE)

    def send_desktop_notification(self, title, message):
        """Envía notificación de escritorio sin bloquear el hilo principal"""
        if NOTIFICATIONS_AVAILABLE and self.config.get("desktop_notify", True):
            try:
                notification.notify(title=title, message=message, app_name='Telegram Monitor', timeout=4)
            except: pass

    async def resolve_ids(self):
        """Resuelve tanto los IDs de grupos como el del usuario destino ANTES de empezar"""
        print(f"\n{Fore.YELLOW}🔄 Sincronizando con Telegram...{Style.RESET_ALL}")
        
        # 1. Resolver Grupos
        groups_to_find = {n: d for n, d in self.config["groups"].items() if d.get("id") is None}
        if groups_to_find:
            print(f"Buscando IDs para {len(groups_to_find)} grupos...")
            async for dialog in self.client.iter_dialogs():
                for g_name in list(groups_to_find.keys()):
                    if g_name.lower() in dialog.name.lower():
                        print(f"{Fore.GREEN}✓ Grupo Encontrado: {dialog.name}{Style.RESET_ALL}")
                        self.config["groups"][g_name]["id"] = dialog.id
                        del groups_to_find[g_name]
            self.save_config()
        
        # Guardar IDs de grupos en memoria
        self.target_chat_ids = [d['id'] for d in self.config["groups"].values() if d.get('id')]
        
        # 2. Resolver Usuario Destino (Personal)
        target = self.config.get("destination_user", "")
        if target:
            try:
                print(f"Buscando usuario destino: {target}...")
                self.destination_entity = await self.client.get_input_entity(target)
                print(f"{Fore.GREEN}✓ Usuario personal localizado exitosamente.{Style.RESET_ALL}")
            except Exception as e:
                print(f"{Fore.RED}❌ Error: No se encontró el usuario '{target}'.{Style.RESET_ALL}")
                print(f"{Fore.YELLOW}Se usará 'Mensajes Guardados' por defecto.{Style.RESET_ALL}")
                self.destination_entity = 'me'
        else:
            self.destination_entity = 'me'

    async def start_monitor(self):
        # Validaciones
        if not self.config["api_id"]:
            print(f"{Fore.RED}❌ Faltan credenciales (Menú > Opción 5).{Style.RESET_ALL}"); input(); return
        
        self.regex_pattern = self.compile_regex()
        if not self.regex_pattern:
            print(f"{Fore.RED}❌ Faltan palabras clave (Menú > Opción 3).{Style.RESET_ALL}"); input(); return

        # Conexión
        print(f"{Fore.CYAN}Conectando cliente...{Style.RESET_ALL}")
        try:
            self.client = TelegramClient('session_max', self.config["api_id"], self.config["api_hash"])
            await self.client.start(phone=self.config["phone"])
        except Exception as e:
            print(f"{Fore.RED}Error conectando: {e}{Style.RESET_ALL}"); input(); return

        # Sincronización
        await self.resolve_ids()
        
        if not self.target_chat_ids:
            print(f"{Fore.RED}❌ No hay grupos válidos detectados.{Style.RESET_ALL}"); await self.client.disconnect(); input(); return

        # --- DEFINICIÓN DEL MANEJADOR DE EVENTOS ---
        @self.client.on(events.NewMessage(chats=self.target_chat_ids))
        async def handler(event):
            try:
                text = event.message.message
                if not text: return

                matches = self.regex_pattern.findall(text)
                
                if matches:
                    chat_title = event.chat.title
                    sender = await event.get_sender()
                    sender_name = sender.first_name if sender else "Desconocido"
                    match_str = ", ".join(matches)
                    
                    # Consola
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"\n{Back.GREEN}{Fore.BLACK} 🔔 DETECTADO {Style.RESET_ALL} {Fore.CYAN}[{timestamp}]{Style.RESET_ALL}")
                    print(f"{Fore.YELLOW}📂 {chat_title}  |  👤 {sender_name}{Style.RESET_ALL}")
                    print(f"{Fore.WHITE}🔑 {match_str}{Style.RESET_ALL}")
                    print(f"{Fore.MAGENTA}💬 {text[:100]}...{Style.RESET_ALL}")
                    print(f"{Fore.BLACK}{Back.WHITE}{'-'*50}{Style.RESET_ALL}")
                    print('\a') 

                    # Reenvío
                    try:
                        clean_id = str(event.chat_id).replace('-100', '')
                        msg_link = f"https://t.me/c/{clean_id}/{event.id}"
                        
                        alert_msg = (
                            f"🚨 **ALERTA {match_str.upper()}**\n\n"
                            f"📂 **Grupo:** {chat_title}\n"
                            f"👤 **De:** {sender_name}\n\n"
                            f"💬 `{text}`\n\n"
                            f"🔗 [Ir al mensaje]({msg_link})"
                        )
                        
                        await self.client.send_message(self.destination_entity, alert_msg, link_preview=False)
                    except Exception as e:
                        logging.error(f"Error reenviando: {e}")

                    # Desktop Notify
                    self.executor.submit(self.send_desktop_notification, f"Alerta: {match_str}", f"{chat_title}: {text[:40]}")

            except Exception as e:
                logging.error(f"Error general en handler: {e}")

        # Pantalla final
        self.clear_screen()
        print(f"{Back.BLUE}{Fore.WHITE} 🚀 MONITOREO ACTIVO - LATENCIA CERO {Style.RESET_ALL}")
        print(f"{Fore.CYAN}• Grupos Activos: {len(self.target_chat_ids)}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}• Destino Alertas: {self.config.get('destination_user', 'Mensajes Guardados')}{Style.RESET_ALL}")
        print(f"\n{Fore.GREEN}El sistema está escuchando. Presiona Ctrl+C para detener.{Style.RESET_ALL}")
        
        await self.client.run_until_disconnected()

    # ==========================================
    # MENÚ PRINCIPAL (CORREGIDO)
    # ==========================================
    async def main_menu(self):
        while True:
            self.print_header("TELEGRAM MONITOR PRO MAX V2")
            
            dest = self.config.get('destination_user', '')
            dest_display = f"{Fore.GREEN}{dest}" if dest else f"{Fore.YELLOW}Mensajes Guardados (Yo)"

            print(f"{Fore.CYAN}1.{Style.RESET_ALL} ▶️  INICIAR SISTEMA")
            print(f"{Fore.CYAN}2.{Style.RESET_ALL} ⚙️  Configurar Grupos")
            print(f"{Fore.CYAN}3.{Style.RESET_ALL} 📝  Configurar Palabras Clave")
            print(f"{Fore.CYAN}4.{Style.RESET_ALL} 👤  Configurar Destinatario [{dest_display}{Style.RESET_ALL}]")
            print(f"{Fore.CYAN}5.{Style.RESET_ALL} 🔑  Configurar Credenciales (Script)")
            print(f"{Fore.CYAN}6.{Style.RESET_ALL} ❌  Salir")
            
            opt = input(f"\n{Fore.YELLOW}Selecciona una opción: {Style.RESET_ALL}")

            if opt == '1':
                await self.start_monitor()
            elif opt == '2':
                await self.manage_groups_menu()
            elif opt == '3':
                await self.manage_keywords_menu()
            elif opt == '4':
                await self.setup_destination()
            elif opt == '5':
                await self.setup_credentials() # CORREGIDO: Ahora usa await y funciona perfecto
            elif opt == '6':
                print(f"{Fore.CYAN}¡Hasta luego!{Style.RESET_ALL}")
                sys.exit()
            else:
                print("Opción no válida")
                await asyncio.sleep(0.5)

if __name__ == "__main__":
    monitor = TelegramMonitorMax()
    try:
        asyncio.run(monitor.main_menu())
    except KeyboardInterrupt:
        print("\n\nSistema detenido correctamente.")
    except Exception as e:
        print(f"\nError fatal: {e}")
        input("Presiona Enter para cerrar.")