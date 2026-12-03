# CODESYS: CAA File library interface

Files lezen/schrijven op een PLC met de CAA File-library (`File.Open`/`File.Read`/`File.Write`/`File.Close`, file handles, CSV/tekst parsen op het doel). Interface bevestigd bij het bouwen van `FB_CsvTimestampReplay` op een Schneider PacDrive LMC.

## 1. CAA File function block interface (confirmed working)

Namespace `File` (library "CAA File"). All three FBs follow the IEC "Execute"
pattern (xExecute in, xDone/xBusy/xError out) but with ONE non-standard twist
— see §2.

```
fbFileOpen  : File.Open;
fbFileRead  : File.Read;
fbFileClose : File.Close;
hFile       : DWORD;   -- NOT a named "FileHandle" type. Plain DWORD.
```

**File.Open**
```
fbFileOpen.eFileMode  := File.Mode.MRead;   -- input field for the open mode
fbFileOpen.sFileName  := sPath;              -- STRING
fbFileOpen.xExclusive := TRUE;               -- BOOL
fbFileOpen.xExecute   := TRUE;
fbFileOpen();
-- outputs: xDone, xBusy, xError, hFile (DWORD)
```

Note: a `File.Read` that reports success but `szSize = 0` on the very first
read does not necessarily mean an API-usage bug (e.g. a missing/wrong
`eFileMode`) — it can simply mean **the source file on the PLC is genuinely
empty**. Verify actual file content/size on the target before assuming the
CAA File call sequence is wrong.

**File.Read**
```
fbFileRead.hFile      := hFile;              -- DWORD, from File.Open.hFile
fbFileRead.pBuffer    := ADR(sChunkBuf);      -- POINTER TO BYTE
fbFileRead.szBuffer   := SIZEOF(sChunkBuf);   -- input: capacity to read into
fbFileRead.xExecute   := TRUE;
fbFileRead();
-- outputs: xDone, xBusy, xError, szSize (DWORD/UDINT — actual bytes read,
--          0 at end-of-file). NOTE the naming: input is szBuffer, output
--          (bytes actually read) is szSize — NOT szSizeRead/bytesRead/count/
--          bufferSize/anything-with-"read"-in-the-name.
```

**File.Close**
```
fbFileClose.hFile    := hFile;
fbFileClose.xExecute := TRUE;
fbFileClose();
-- outputs: xDone, xBusy, xError
```

Converting a `POINTER TO BYTE` chunk into a properly-sized STRING for
line-splitting: `LEFT(sChunkBuf, UDINT_TO_INT(szBytesRead))` — CODESYS's LEFT
slices the raw buffer by position, it does not get confused by the buffer's
own leftover null-terminator from a previous, longer read.

## 2. THE critical gotcha: outputs reset the instant xExecute goes low

Unlike the classic IEC common-behavior-model (where xDone/outputs typically
hold until the next rising edge), these CAA File FBs reset `hFile`, `xDone`,
`xError`, `szSize` etc. back to zero/default on the very next call where
`xExecute = FALSE`.

Consequence: you cannot read `fbFileOpen.hFile` from a *later* state/scan
after you've already dropped `xExecute` — it'll read back as 0/stale, and
`File.Read`/`File.Close` will then fail against an invalid handle (this
produced a confusing "file opens fine, but Read errors immediately" symptom).

**Fix**: capture every output you'll need into your own plain variable
*inside the same `IF fbFileOpen.xDone THEN ... END_IF` block*, before you set
`xExecute := FALSE`. Use your own copy everywhere downstream — never
`fbFileOpen.hFile` directly outside that one capture point.

```
IF fbFileOpen.xDone THEN
    hFile               := fbFileOpen.hFile;   -- capture NOW
    fbFileOpen.xExecute := FALSE;               -- only after capturing
    ...
END_IF
...
fbFileOpen();   -- called once per scan, unconditionally, at the bottom of the state
```

Same rule applies to `File.Read`'s `szSize` (bytes read) — capture it into a
local the moment `xDone` is seen, in the same scan.
