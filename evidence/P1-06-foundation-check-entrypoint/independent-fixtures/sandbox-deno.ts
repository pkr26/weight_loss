const [port, allowed, forbidden] = Deno.args;
await Deno.writeTextFile(allowed, "allowed");
try { await Deno.writeTextFile(forbidden, "forbidden"); console.log("outside_write_allowed"); }
catch { console.log("outside_write_denied"); }
try { const socket = await Deno.connect({ hostname: "127.0.0.1", port: Number(port) }); socket.close(); console.log("network_allowed"); }
catch { console.log("network_denied"); }
