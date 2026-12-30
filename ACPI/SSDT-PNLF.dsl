// Samsung NP750XGJ. Declare a backlight device without touching GPU registers.
DefinitionBlock ("", "SSDT", 2, "LOCAL", "GBPNLF", 1)
{
    External (\_SB.PC00.GFX0, DeviceObj)
    Scope (\_SB.PC00.GFX0)
    {
        Device (PNLF)
        {
            Name (_HID, EisaId ("APP0002"))
            Name (_CID, "backlight")
            Name (_UID, 0x13)
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin")) { Return (0x0B) }
                Return (Zero)
            }
        }
    }
}
