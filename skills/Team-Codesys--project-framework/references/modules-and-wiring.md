# Modules, addressing and communication

## Machine → units → submodules

- **`FB_MainMachine`** (project) extends **`FB_MainMachine_Base`** (generated). It owns the global
  services: `fbMsg` (operator messages), `fbDiag` (diag log), retain save timer, safety distribution,
  and it calls the units.
- A **unit / main module** (e.g. `U1_INFEED`, `U2_PROCESS`) is `FB_EQ_<Unit>` extending `FB_EQ_<Unit>_Base`.
  Its `Program_Active` is a **generic orchestrator** (`Base_Program_*`): start / init / end-of-cycle /
  stop, and it propagates Auto / Stop / EmptyModule / PrepareEndShift to its submodules. A main module
  usually has **no devices of its own**.
- **Submodules** (e.g. `U1_1_TRANSFER`, `U1_7_PNP`) do the work. Either a project-specific
  `FB_EQ_<Sub>` + `_Base`, or an instance of a **generic type** `FB_EQ_U_<Type>` (e.g. `FB_EQ_U_PNP`).
  One type can have many instances with different names — find them with `FindInCode ": FB_EQ_<TYPE>;"`.
- **Device FBs** are declared in the `_Base`: `fbCyl_*` (`FB_Cylinder`), `fbSens_*` (`FB_Sensor`),
  axes, robots (`RM.FB_RoboticModule` + `ST_Trajectory`). Generic types use generic device names
  (`C_Transfer`, `M_Spindle`, `R_PNP`); the submodule's GVL maps the physical I/O onto them.
- Helper FBs (stoppers, lifts, drop-off/pick-up, pnp) run their **own step machines** and log under their
  own display name.

### Common actions/methods on a module

| Name | Role |
|---|---|
| `Program_Active` | start/init/EOC/stop orchestration (generic) |
| `Logic_active` / `Base_Logic_active` | per-cycle logic; in MainMachine: the wiring between modules |
| `SubModules_Action` / `Base_SubModules_Action` | calls the submodules (and wires helper FBs inside a module) |
| `ExecuteBreakpoint` | breakpoint / step-by-step handling; messages are often raised here |
| `Base_Program_Messages` | shared message-step handling (called from the message steps via `SUPER^`) |
| `SafeToMove` | collision-prevention code (standard) |
| `Oee` | OEE reason (only if the project has OEE — see optional-subsystems.md) |

Project code usually calls `SUPER^.<Base action>()` first, then adds its own.

## Addressing things machine-wide

| What | Pattern |
|---|---|
| Module instance | `GVL_EQ_<INSTANCE>.fbEQ_<INSTANCE>.<member>` |
| Program interface | `G_stProgramInterface_st<MODULE>.st<SUB>.<field>` (e.g. `…stU1_INFEED.stU1_1_TRANSFER`) |
| Configuration | `G_stConfiguration.st<PARENT>.st<INSTANCE>…` |
| Retains | `G_stRetains.st<MODULE>…` (see retains-config-tasks.md) |
| Inside a module | `iq_stProgramInterface.rstFrom<X>` / `rstTo<X>`, `iq_stConfiguration`, `iq_stRetains` |

## How modules talk to each other

- Communication follows the handshake of the coding standards (Execute / CommandState / DoInit /
  InitDone / Abort; see [[Team-Codesys--programming]] → `references/communication-handshake.md`).
- **The wiring is in one place:** `TemplateBase;MainMachine_Base;FB_MainMachine_Base;Main_Actions;Base_Logic_active`,
  section **"Communication between EQ's"**. Each `rstFrom<X>` is set with `REF=` to a channel named
  `stFrom<SrcModule>_<SrcPort>_To_<DstModule>_<DstPort>`.
- **That wiring is authoritative; comments are not.** The **destination port name** tells the
  relationship (`…_Infeed`, `…_Outfeed`, `…_Process1`). The same interface name can be infeed in one
  module and outfeed in another (`rstFromDie1`).
- Inside a module, helper FBs are wired in `SubModules_Action`.
- **Across PLCs**: structs `G_stCx_Cy : ST_CommCxCy` in `Application;GVL;COMM;GVL_COMM`, moved by a
  TCP socket program (`LIBS;SOCKET;PRG_SocketCom`) called from `FB_MainMachine;…;Logic_active`, which
  first calls `SUPER^.Base_Logic_active()` (intra-PLC) and then binds the cross-PLC structs.
  Output assembly into those structs: `MainMachine;IO;OUTPUTS;HWCopy_Outputs;LinkToOtherController`.
- **Modbus TCP** (HMI server, clients to third-party PLCs): lives in **`MainMachine;PRG_COMM`**
  (`TASK_17_Comm`) with `AUT_ModbusTCP_PD`. The HMI `FB_ModbusServer` is set up there behind an `xInitMB`
  flag (re-init on online change, because the jobs hold addresses). New Modbus links go there too, as
  methods of `PRG_COMM` with their own `xInit…` flag (house convention). Feed the existing `G_stComm_*` structs, so the per-field `LinkComm…` logging keeps working.
- **Safety**: one PLC can be the safety master and distribute per-module flags
  (`G_stProgramInterface_st<Unit>.i_stSafetyInputs.i_xDoorsOK`) to the others over the same sockets.
