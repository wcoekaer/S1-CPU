import pcbnew as k
b=k.LoadBoard('finalbase.kicad_pcb');b.SetCopperLayerCount(4)
k.ExportSpecctraDSN(b,'four-raw.dsn')
