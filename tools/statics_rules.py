"""Which fixed objects become loose, what they are called and what they weigh.

(editor ID pattern, name, inventory mass, kind). First match wins, no match leaves the object alone.
Kinds: item; box, a container that can also be taken; cart, a container that can only be dragged.
Left out on purpose: furniture, shelving, lockers, wall-mounted things, building kits (pipes, panels,
consoles, planters), signs, quest objects, headstones, and open racks, trays and carts for which the
game has no loose version: a plain box around them would push out what lies on them.
"""
C='White Black Blue Brown Red Yellow'.split()
RULES=[
 ('AirPurifier01','Air Purifier',6,'item'),('(Med|Chem)Kit01Static0[12]',None,1,'item'),('FireExtinguisherBase01','Fire Extinguisher',1.6,'item'),
 ('GeneratorSmall01','Portable Generator',15,'item'),('PalletPlastic01','Plastic Pallet',4,'item'),('Toaster0[12]Static','Toaster',2,'item'),
 ('Seed_Accelerator01_Pod0\\d','Seed Pod',.1,'item'),
 ('UtilityCart0(3A|3B|4B)|IH_UtilityCart0(3A|4B)','Utility Cart',8,'cart'),('IH_MedicalGenCart01b?|MedicalGenCart01b?Static','Medical Cart',8,'cart'),
 
 # Akila
 ('AK_Bag_Produce01_Empty','Empty Produce Bag',.2,'item'),('AK_Bag_Produce.*','Produce Bag',2,'item'),('AK_Bin_Metal01_Fruits','Fruit Bin',5,'item'),('AK_Bin_Metal01_Spices','Spice Bin',5,'item'),
 ('AK_Bug_Zapper_Standing_01','Bug Zapper',2,'item'),('AK_Bug_Zapper_Hanging_01','Bug Zapper',2,'hung'),('AK_Trash_Can_01','Trash Can',4,'item'),
 ('AK_Hanging_String_Lantern_01','Lantern',.5,'hung'),('Ak_FieldDesk_Close01','Folded Field Desk',10,'item'),
 ('Ak_Wall_Light_Desktop','Desk Light',2,'item'),('AK_FootLocker01_Static','Foot Locker',5,'box'),
 # Bathroom, bedding, clothes
 ('BathIndToiletpaperRoll01','Toilet Paper Holder',.5,'hung'),('BathTowels0\\d','Folded Towels',.5,'item'),('BedCovers_Roll01','Rolled Bedding',1.5,'item'),('Blanket0\\d','Blanket',1,'item'),
 ('Bodybag0\\d','Body Bag',10,'item'),('Clothing_Ground_Jeans_01','Jeans',.5,'item'),('Clothing_Ground_TopLongSleeve_01','Long-Sleeved Shirt',.3,'item'),('HangingTowels0\\d','Hanging Towel',.3,'hung'),
 ('LaundryHamper01Static','Laundry Hamper',2,'item'),
 # Books, paper, office
 ('Book(Large|Medium|Small)01|BookGeneric01|BookOmega01','Book',.5,'item'),('BookStack0\\d','Stack of Books',1.5,'item'),('StackOfPaperWork0\\d','Stack of Paperwork',.5,'item'),
 ('NotebookShelf01','Row of Notebooks',2,'item'),('DesktopPC_Keyboard01','Keyboard',.5,'item'),('Deskfan0\\d(Static)?','Desk Fan',1.5,'item'),
 ('DeskTop_Terminal01_Broken0\\d','Broken Desktop Computer',4,'item'),('DeskTop_Terminal0.*','Desktop Computer',5,'item'),('DeskTop_ConferencePhone_01','Conference Phone',.5,'item'),
 ('Stand_alone_terminal_(01|On)','Desktop Terminal',4,'item'),('MobileTerminal_01','Mobile Terminal',10,'item'),('Office_WhiteBoard_Stand01','Whiteboard on a Stand',6,'item'),('Podium01','Podium',10,'item'),
 *[('FilingStorageBox%s_01Static'%c,('%s Filing Box'%c).replace('Black ',''),1,'box') for c in C],('xSC_FilingStorageBox01','Filing Box',1,'box'),
 *[('FilingStorageBox%s_02Static'%c,('%s Filing Box'%c).replace('Black ',''),1,'item') for c in C],('xSC_FilingStorageBox03','Filing Box',1,'item'),
 *[('FilingStorageBox%s_Lid01Static'%c,('%s Filing Box Lid'%c).replace('Black ',''),.2,'item') for c in C],
 # Light and decoration
 ('CandleGen_.*|Exotic_Candle0\\d','Candle',.2,'item'),('LampDeskGen0\\d_.*|LampDesk0\\d(On|Off)','Desk Lamp',1,'item'),('LampDualDesk01','Desk Lamp',2,'item'),
 ('LampTable0.*|LampGenie01|LampFloor02_TableLamp01_.*','Table Lamp',2,'item'),('LampFloor01','Floor Lamp',5,'item'),('PaperLantern01_.*','Paper Lantern',.3,'hung'),
 ('PictureFrame_(Fancy|Set).*|Picture_Frame_0\\d|PaintingFancy.*|PosterFancy.*','Framed Picture',3,'hung'),
 ('PlanterModVase01','Vase',1,'item'),('Plant_Succulent_LG0\\d','Potted Succulent',1,'item'),('PlantPot_PlantCordyline0\\d','Potted Cordyline',4,'item'),
 
 ('AstroGlobe0\\d|NA_AstroGlobe01','Astronomical Globe',5,'item'),('CelestialGlobe01','Celestial Globe',4,'item'),('MagnifyingGlassDesktop01','Desktop Magnifier',.5,'item'),
 ('ModelApollo11','Apollo 11 Model',.5,'item'),('ModelVostok01','Vostok 1 Model',.5,'item'),('SpaceShuttleDiscovery01','Space Shuttle Model',.5,'item'),('ModelShip.*','Model Ship',1,'item'),
 ('Model_DeimosShip01','Model Starship',4,'item'),('Miniature_Stroud_Engine_01','Miniature Engine',2,'item'),('Miniature_Stroud_Reactor_01','Miniature Reactor',4,'item'),
 ('RadioDirectionFinder01','Radio Direction Finder',4,'item'),('SextantCase01','Sextant Case',1,'item'),('ShipsBinnacle01','Ship Binnacle',10,'item'),('ViolinAndStand01','Violin on a Stand',2,'item'),
 ('VaruunSnakeStatue0\\d','Snake Statue',10,'item'),('Meteorite.*','Meteorite',8,'item'),('Dartboard0[12]','Dartboard',2,'hung'),('RedMile_Mic01','Microphone Stand',2,'item'),
 # Kitchen
 ('CoffeeBrewingMachine01','Coffee Machine',4,'item'),('CoffeeMachineLarge01_.*','Large Coffee Machine',10,'item'),('CoffeeToGoCupEmpty01Static','Empty Coffee Cup',.05,'item'),
 ('DrinkMachine_Tabletop01','Tabletop Drink Machine',10,'item'),
 ('Kitchenware_Dishtowels_0[1-4]','Dish Towel',.2,'item'),('Kitchenware_Storagecontainer02_Static','Small Food Container',.2,'item'),('Watercooler01','Water Cooler',10,'item'),
 # Boxes, bins, crates
 ('CardboardBox0\\d','Cardboard Box',1,'box'),('CardboardBox_Stacked0.*','Stack of Cardboard',2,'item'),('StorageBinA_0\\d','Storage Bin',1,'box'),('StorageBinB_01','Long Storage Bin',2,'box'),
 ('BioHazardBox01(_DecalsAdded)?','Biohazard Box',2,'box'),('CrateGeneric_A0\\d','Storage Crate',3,'box'),('CrateGeneric_Cloth_A0\\d','Covered Crate',3,'box'),
 ('Crate_MerchGen01C','Folding Crate',5,'box'),('Crate_MerchGen01[ABD].*(?<!Open)_Nobrand|Crate_MerchGen01C_Nobrand|Crate_MerchGen01[AB]','Merchandise Crate',5,'box'),
 ('CrateStackable[AB]_0[123]','Stackable Crate',6,'box'),('CrateStackable[A-D]_00Pallet_01','Crate Pallet',5,'item'),('Crate_MilitarySupply_Pallet01','Supply Pallet',6,'item'),
 ('Crate_WaterBrick01','Water Container',4,'item'),('Crate_WaterBrick02','Stacked Water Containers',8,'item'),('BlendDrinkCrate01','Drink Crate',3,'box'),('Container_LifeJacket0\\d','Life Jacket Container',5,'box'),
 ('Crate_Seafood0.*','Seafood Crate',5,'item'),('Hydroponics_Storagebin0\\dClosedFull','Hydroponics Bin',2,'item'),
 ('SpacePouch_Sm0\\d','Small Cargo Pouch',1,'item'),('SpacePouch_Med0\\d','Cargo Pouch',2,'item'),('SpacePouch_X?Lg0\\d','Large Cargo Pouch',4,'item'),('Hangingpouch0\\d','Hanging Pouch',.5,'hung'),
 # Barrels, trash, salvage
 ('WasteBarrelDrum_Closed01','Barrel',10,'item'),('WasteOrganicBarrelDrum_Closed01','Organic Waste Barrel',10,'item'),('FertilizerBarrel_01','Fertilizer Barrel',10,'item'),
 ('TrashBag01','Trash Bag',1.5,'item'),('TrashBag0[23]','Flat Trash Bag',.5,'item'),('TrashPile.*','Pile of Trash',2,'item'),
 ('Trashbin_01|Trashbin01|TrashbinIndustrial01','Trash Bin',6,'item'),('TrashLargeContainer02','Large Trash Bin',10,'item'),
 ('FoundJunk0[123]_STATIC','Salvaged Cushion',.5,'item'),('FoundJunk04_STATIC','Salvaged Drawer',1.5,'item'),('FoundJunk05_STATIC','Salvaged Pouch',.5,'item'),('FoundJunk06b?_STATIC','Salvaged Computer',4,'item'),
 ('GenDebrisChunkPanel0\\d','Scrap Panel',6,'item'),('GenDebrisChunkPipe01','Scrap Pipe',5,'item'),('MetalSheet_Small01','Metal Sheets',3,'item'),
 
 # Work and building sites
 ('Cart_02_Standing01_Static','Hand Truck',5,'item'),('Caution_Cone0[12]Static','Caution Cone',1,'item'),('CementBags_0\\d','Cement Bags',10,'item'),('Dolly_01','Dolly',4,'item'),
 ('FloodLamp_Handheld.*','Handheld Flood Lamp',.6,'item'),('FloodLamp_Small_(Off|On)01','Small Flood Lamp',2,'item'),
 ('FloodLamp_TripodFull.*','Tripod Flood Lamp',6,'item'),('PortableLightPole0\\d','Portable Light Pole',3,'item'),('HeaterStanding01','Standing Heater',5,'item'),
 ('PlasticTarp01','Plastic Tarp',1,'item'),('PlasticTarp_Roll0.*','Rolled Tarp',3,'item'),('RopeSpool_Large_Full','Large Rope Spool',10,'item'),('RopeSpool_Large_Empty','Empty Rope Spool',5,'item'),('Rope_Bundle0\\d','Rope Bundle',1,'item'),
 ('Sawhorse01_static','Sawhorse',3,'item'),('StepLadderSmall_Folded01Static','Folded Stepladder',3,'item'),('StepLadderSmall_Standing01Static','Stepladder',3,'item'),('GenFootStool01b?Static','Footstool',2,'item'),
 ('Welder01Static','Welder',8,'item'),('Firepit_Portable01','Portable Fire Pit',6,'item'),('NetBundle01','Net Bundle',3,'item'),('FishnetGround_Ball','Rolled Fishing Net',2,'item'),('PlasticFloat02','Fishing Float',.5,'item'),
 ('Bootleg_Moonshine_Setup01','Moonshine Still',6,'item'),('FishCorpseSmall0\\d','Dead Fish',3,'item'),
 # Science and medicine
 ('HydroponicSampler_Plant0.*','Plant Sample',.2,'item'),('Diagnosticmachine0\\d','Diagnostic Machine',10,'item'),
 ('MedicalIVStand01Static','IV Stand',3,'item'),('MedicalGenCart02_Bin0\\d_Static','Medical Cart Bin',.8,'item'),('MedicalGenCart02_Tray_Static','Medical Cart Tray',.4,'item'),
 ('MedicalPatientMonitorDesk01Static','Desktop Patient Monitor',3,'item'),('MedicalPatientMonitorStand01Static','Patient Monitor Stand',5,'item'),('MedicalPatientMonitor01Static','Patient Monitor',7,'item'),('Wheelchair01','Wheelchair',8,'item'),
 ('Skeleton_Human_Skull.*','Human Skull',.5,'item'),
]

# Physics of a loose version of the same object in the game, found by equal bounds and parts. {mesh: donor mesh}
# Carts with a frame of convex parts and loose drawers: one loose body with the frame's own shape (tools/frame.py).
# {mesh: mesh with that frame}. The static versions have the same size and look.
FRAMES={
 'setdressing\\interactivehavok\\ih_medicalgencart01.nif':'setdressing\\interactivehavok\\ih_medicalgencart01.nif',
 'setdressing\\interactivehavok\\ih_medicalgencart01b.nif':'setdressing\\interactivehavok\\ih_medicalgencart01b.nif',
 'setdressing\\medical\\medicalgencart01\\medicalgencart01static.nif':'setdressing\\interactivehavok\\ih_medicalgencart01.nif',
 'setdressing\\medical\\medicalgencart01\\medicalgencart01bstatic.nif':'setdressing\\interactivehavok\\ih_medicalgencart01b.nif',
}
FRAME_MASS=15 # as the game's own loose carts
# Height at which the next one stands on it, where the rim goes higher. Measured from stacks in the Lodge.
TOP=[('CrateStackable[AB]_0\\d',.66),('CrateStackable[A-D]_00Pallet_01',.10)]
DONORS={
 'setdressing\\cart_02\\cart_02_standing01_static.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_cart_02_standing01.nif',
 'setdressing\\caution\\caution_cone01static.nif':'setdressing\\caution\\caution_cone01.nif',
 'setdressing\\caution\\caution_cone02static.nif':'setdressing\\caution\\caution_cone02.nif',
 'setdressing\\container\\storagebina_02.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_storagebina_02.nif',
 'setdressing\\container\\storagebina_03.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_storagebina_03.nif',
 'setdressing\\container\\storagebina_04.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_storagebina_04.nif',
 'setdressing\\crates\\merchcrates\\crate_foldablegen01.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_crate_merchgen01c_nobrand.nif',
 'setdressing\\crates\\merchcrates\\crate_merchgen01a.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_crate_merchgen01a_nobrand.nif',
 'setdressing\\crates\\merchcrates\\crate_merchgen01a_nobrand.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_crate_merchgen01a_nobrand.nif',
 'setdressing\\crates\\merchcrates\\crate_merchgen01b.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_crate_merchgen01b_nobrand.nif',
 'setdressing\\crates\\merchcrates\\crate_merchgen01b_nobrand.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_crate_merchgen01b_nobrand.nif',
 'setdressing\\crates\\merchcrates\\crate_merchgen01c_nobrand.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_crate_merchgen01c_nobrand.nif',
 'setdressing\\filingstoragebox\\filingstoragebox03static.nif':'setdressing\\filingstoragebox\\filingstoragebox02.nif',
 'setdressing\\filingstoragebox\\filingstorageboxlid01static.nif':'setdressing\\filingstoragebox\\filingstorageboxlid01.nif',
 'setdressing\\floodlamps\\floodlamp_handheldoff01.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_floodlamp_handheldon01.nif',
 'setdressing\\floodlamps\\floodlamp_handheldon01.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_floodlamp_handheldon01.nif',
 'setdressing\\found\\foundjunk01_static.nif':'setdressing\\found\\foundjunk01.nif',
 'setdressing\\found\\foundjunk02_static.nif':'setdressing\\found\\foundjunk02.nif',
 'setdressing\\found\\foundjunk03_static.nif':'setdressing\\found\\foundjunk03.nif',
 'setdressing\\found\\foundjunk04_static.nif':'setdressing\\found\\foundjunk04.nif',
 'setdressing\\found\\foundjunk06_static.nif':'setdressing\\found\\foundjunk06.nif',
 'setdressing\\found\\foundjunk06b_static.nif':'setdressing\\found\\foundjunk06b.nif',
 'setdressing\\hydroponics\\storage\\hydroponics_storagebin01closedfull.nif':'setdressing\\hydroponics\\storage\\hydroponics_storagebin01closedempty.nif',
 'setdressing\\hydroponics\\storage\\hydroponics_storagebin02closedfull.nif':'setdressing\\hydroponics\\storage\\hydroponics_storagebin02closedempty.nif',
 'setdressing\\interactivehavok\\ih_utilitycart03a.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_utilitycart03a.nif',
 'setdressing\\interactivehavok\\ih_utilitycart04b.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_utility_cart04b.nif',
 'setdressing\\medical\\medicalgencart02\\medicalgencart02_bin01_static.nif':'setdressing\\medical\\medicalgencart02\\medicalgencart02_bin01_havok.nif',
 'setdressing\\medical\\medicalgencart02\\medicalgencart02_bin02_static.nif':'setdressing\\medical\\medicalgencart02\\medicalgencart02_bin02_havok.nif',
 'setdressing\\medical\\medicalgencart02\\medicalgencart02_tray_static.nif':'setdressing\\medical\\medicalgencart02\\medicalgencart02_tray_havok.nif',
 'setdressing\\medical\\medicalpatientmonitor\\medicalpatientmonitor01static.nif':'setdressing\\medical\\medicalpatientmonitor\\medicalpatientmonitor01.nif',
 'setdressing\\medical\\medicalpatientmonitor\\medicalpatientmonitordesk01static.nif':'setdressing\\medical\\medicalpatientmonitor\\medicalpatientmonitordesk01.nif',
 'setdressing\\medical\\medicalpatientmonitor\\medicalpatientmonitorstand01static.nif':'setdressing\\medical\\medicalpatientmonitor\\medicalpatientmonitorstand01.nif',
 'setdressing\\neon\\trashbag01.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_trashbag01_moveable.nif',
 'setdressing\\utilitycarts\\utility_cart04b.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_utility_cart04b.nif',
 'setdressing\\utilitycarts\\utilitycart03a.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_utilitycart03a.nif',
 'setdressing\\utilitycarts\\utilitycart03b.nif':'setdressing\\dlc001\\oracle\\floatingobjects\\sfbgs001_utilitycart03a.nif',
}
