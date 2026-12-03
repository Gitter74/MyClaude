# Keyboard

Bediening op een touchscherm zonder fysiek toetsenbord.

- **`PopupKeyboard`** met `Frm_Alpha`, `Frm_Numeric`, `Frm_Special`, `Frm_Dialog` —
  `enumKeyboardType` en `ET_KeyboardActivation` bepalen welke verschijnt.
- **`TouchEditBox`** en **`TouchEditComboBox`** — invoervelden die dat toetsenbord zelf
  oproepen. De `MyTouchEditBox` in `Klant_Functions` bouwt hierop voort.
- **`UnitConversions`** met `IF_UnitConversions`, `enum_ValueType`,
  `enum_DistanceType`, `enum_AngleType` — mm/inch en graden/radialen, plus
  `SetDistance()` / `GetUnit()` die je in schermteksten terugziet.
- **`OpenFileDlg`** / **`SaveFileDlg`** — touchvriendelijke bestandsdialogen met
  `SaveLastFilesID` om per gebruikssituatie de laatste map te onthouden.
