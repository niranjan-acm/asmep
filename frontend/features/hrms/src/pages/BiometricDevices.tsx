import { Button, Field, Input, Panel } from "@platform/ui";
import { useList } from "../api";
import { ErrorNote } from "../components/common";
import { useDeviceAction } from "../hooks/useAttendance";

type Device = {id:string; name:string; is_active:boolean; last_seen_at:string|null};
export function BiometricDevices() {
  const devices = useList<Device>("biometric-devices");
  const action = useDeviceAction();
  return <Panel title="Tenant biometric terminals">
    <p>New terminals without a location can submit punches across the tenant. Store the key privately.</p>
    <form className="row" onSubmit={e=>{
      e.preventDefault();
      const json = Object.fromEntries(new FormData(e.currentTarget));
      action.mutate({json});
    }}>
      <Field label="Name"><Input name="name" required maxLength={120}/></Field>
      <Field label="Serial number"><Input name="serial_number" maxLength={64}/></Field>
      <Button type="submit" disabled={action.isPending}>Register</Button>
    </form>
    <ErrorNote error={action.error || devices.error}/>
    {action.data?.api_key && <p>One-time device key <code>{action.data.api_key}</code>
      <Button onClick={()=>action.reset()}>Hide</Button></p>}
    {devices.data?.map(d=><p key={d.id}>{d.name} · {d.last_seen_at ?? "Never connected"}{" "}
      <Button small disabled={action.isPending} onClick={()=>action.mutate({id:d.id,json:{is_active:!d.is_active}})}>
        {d.is_active ? "Disable" : "Enable"}
      </Button></p>)}
  </Panel>;
}
