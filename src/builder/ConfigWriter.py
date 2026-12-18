
from builder.Sizes import Sizes
import os

from builder.helper import OUTPUT_FOLDER, getSpriteMasks, musicExists, screenExists

class ConfigWriter:
    def __init__(self, basicConfigPath, initialAddress, sizes: Sizes):
        self.initialAddress = initialAddress
        self.basicConfigPath = basicConfigPath
        self.sizes = sizes

    def execute(self):
        currentAddress = self.initialAddress
        with open(self.basicConfigPath, 'a') as config_bas:
            self.__setFileHandler(config_bas)
            self.__write("\n' Memory bank 7\n")
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.TITLE_SCREEN_STRING(), currentAddress)
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.ENDING_SCREEN_STRING(), currentAddress)
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.HUD_SCREEN_STRING(), currentAddress)
                
            if screenExists("intro"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.INTRO_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE INTRO_SCREEN_ENABLED\n")
                
            if screenExists("gameover"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.GAMEOVER_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE GAMEOVER_SCREEN_ENABLED\n")
                
            if screenExists("gamemap"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.GAMEMAP_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE GAMEMAP_SCREEN_ENABLED\n")
                
            if screenExists("credits"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.CREDITS_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE CREDITS_SCREEN_ENABLED\n")

            if screenExists("redefine"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.REDEFINE_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE REDEFINE_SCREEN_ENABLED\n")

            if screenExists("instructions"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.INSTRUCTIONS_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE INSTRUCTIONS_SCREEN_ENABLED\n")

            # nivel completado (solo se genera en arcade / levels): mismo orden que build.py y dataLoader.bas
            if os.path.isfile(OUTPUT_FOLDER + "levelcomplete.scr.zx0"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.LEVELCOMPLETE_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE LEVELCOMPLETE_SCREEN_ENABLED\n")

            if screenExists("hud2"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.HUD2_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE HUD2_SCREEN_ENABLED\n")

            # solo se comprime si hay textos de aventura (gameScreenList)
            if os.path.isfile(OUTPUT_FOLDER + "adventuretexts.scr.zx0"):
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.ADVENTURETEXTS_SCREEN_STRING(), currentAddress)
                self.__write("#DEFINE ADVENTURETEXTS_SCREEN_ENABLED\n")
                

            currentAddress = self.initialAddress
            self.__write("\n' Memory bank 4\n")

            currentAddress = self.__writeDeclarationAndIncrement(Sizes.VTPLAYER_STRING(), currentAddress)
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.MUSIC_STRING(), currentAddress)
            if musicExists("title"):
                self.__write("#DEFINE MUSIC_TITLE_ENABLED\n")
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.MUSIC_TITLE_STRING(), currentAddress)
            if musicExists("music2"):
                self.__write("#DEFINE MUSIC_2_ENABLED\n")
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.MUSIC_2_STRING(), currentAddress)
            if musicExists("music3"):
                self.__write("#DEFINE MUSIC_3_ENABLED\n")
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.MUSIC_3_STRING(), currentAddress)
            if musicExists("ending"):
                self.__write("#DEFINE MUSIC_ENDING_ENABLED\n")
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.MUSIC_ENDING_STRING(), currentAddress)
            if musicExists("gameover"):
                self.__write("#DEFINE MUSIC_GAMEOVER_ENABLED\n")
                currentAddress = self.__writeDeclarationAndIncrement(Sizes.MUSIC_GAMEOVER_STRING(), currentAddress)
                
            self.__write("#DEFINE SPRITES_IN_BANK\n")
            if getSpriteMasks():
                self.__write("#DEFINE ENABLE_SPRITE_MASKS\n")
            currentAddress = self.initialAddress
            self.__write("\n' Memory bank sprites 6 (spritesBank)\n")
            self.__write("#DEFINE SPRITES_BANK_ADDRESS " + str(currentAddress) + "\n")
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.SPRITES_DATA_STRING(), currentAddress)

            self.__write("\n")

            currentAddress = self.initialAddress
            self.__write("\n' Memory bank maps (mapsBank)\n")
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.MAPS_DATA_STRING(), currentAddress)
                
            self.__write("\n")

            currentAddress = self.initialAddress
            self.__write("\n' Memory bank text 4\n")
                
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.TEXTS_DATA_STRING(), currentAddress)
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.SCREEN_TITLES_DATA_STRING(), currentAddress)
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.MESSAGES_DATA_STRING(), currentAddress)
                
            self.__write("\n")

            currentAddress = self.initialAddress
            self.__write("\n' Memory bank default\n")
            # fx al principio del banco del juego (el player esta ensamblado para $C000)
            currentAddress = self.__writeDeclarationAndIncrement(Sizes.BEEP_FX_STRING(), currentAddress)
            for key, value in vars(self.sizes).items():
                if key in Sizes.getKeysToMemoryBank():
                    continue
                currentAddress = self.__writeDeclarationAndIncrement(key, currentAddress)

            self.__writeDeclarationAndIncrement(Sizes.CUSTOM_FONT_STRING(), currentAddress)
    
    def __setFileHandler(self, fileHandler):
        self.fileHandler = fileHandler
    
    def __getDeclaration(self, name, address):
        return "const {}_ADDRESS as uinteger={}\n".format(name, address)

    def __write(self, content):
        self.fileHandler.write(content)
        
    def __writeDeclarationAndIncrement(self, name, address):
        self.__write(self.__getDeclaration(name, address))
        return address + getattr(self.sizes, name)