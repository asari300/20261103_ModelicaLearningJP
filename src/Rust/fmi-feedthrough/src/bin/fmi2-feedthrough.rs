//! Narrow FMI 2 CS example for the official Feedthrough FMU on Linux x86_64.
use std::{ffi::{c_char, c_int, c_void, CStr, CString}, os::unix::ffi::OsStrExt, path::Path, ptr, sync::atomic::{AtomicBool, Ordering}};
#[link(name="dl")]
extern "C" { fn dlopen(p:*const c_char, flags:c_int)->*mut c_void; fn dlsym(h:*mut c_void, s:*const c_char)->*mut c_void; fn dlclose(h:*mut c_void)->c_int; fn dlerror()->*const c_char; }
extern "C" { fn fmi_logger(env:*mut c_void, instance:*const c_char, status:c_int, category:*const c_char, message:*const c_char, ...); fn calloc(n:usize, size:usize)->*mut c_void; fn free(p:*mut c_void); }
type Component = *mut c_void;
#[repr(C)]
struct Callbacks { logger: Option<unsafe extern "C" fn(*mut c_void,*const c_char,c_int,*const c_char,*const c_char,...)>, allocate: Option<unsafe extern "C" fn(usize,usize)->*mut c_void>, free: Option<unsafe extern "C" fn(*mut c_void)>, step_finished: Option<unsafe extern "C" fn(*mut c_void,c_int)>, environment:*mut c_void }
struct Library(*mut c_void);
impl Drop for Library { fn drop(&mut self) { unsafe { dlclose(self.0); } } }
impl Library {
    unsafe fn symbol(&self, name: &str) -> Result<*mut c_void,String> {
        let n=CString::new(name).unwrap(); let p=dlsym(self.0,n.as_ptr());
        if p.is_null() { Err(format!("missing symbol {name}")) } else { Ok(p) }
    }
}
type FreeInstance=unsafe extern "C" fn(Component); static FATAL:AtomicBool=AtomicBool::new(false); // FMI 2.0.5: after fmi2Fatal no call is allowed, not even fmi2FreeInstance
struct Instance { c:Component, free:FreeInstance }
impl Drop for Instance { fn drop(&mut self) { if !FATAL.load(Ordering::SeqCst) { unsafe { (self.free)(self.c) } } } }
fn status(name:&str, s:c_int)->Result<(),String> { if s<=1 && s>=0 { if s==1 { eprintln!("{name}: warning"); } Ok(()) } else { if s==4 { FATAL.store(true,Ordering::SeqCst); } Err(format!("{name}: FMI status {s}")) } }
fn run(root:&Path)->Result<(),String> {
    let root=root.canonicalize().map_err(|e|e.to_string())?;
    let libpath=CString::new(root.join("binaries/linux64/Feedthrough.so").as_os_str().as_bytes()).map_err(|e|e.to_string())?;
    let raw=unsafe { dlopen(libpath.as_ptr(),2) };
    if raw.is_null() { return Err(unsafe { let e=dlerror(); if e.is_null() { "dlopen failed".into() } else { CStr::from_ptr(e).to_string_lossy().into_owned() } }); }
    let lib=Library(raw);
    macro_rules! sym { ($name:literal,$t:ty) => {{ let p=unsafe { lib.symbol($name)? }; unsafe { std::mem::transmute::<*mut c_void,$t>(p) } }} }
    type Instantiate=unsafe extern "C" fn(*const c_char,c_int,*const c_char,*const c_char,*const Callbacks,c_int,c_int)->Component;
    type Setup=unsafe extern "C" fn(Component,c_int,f64,f64,c_int,f64)->c_int;
    type Simple=unsafe extern "C" fn(Component)->c_int;
    type Real=unsafe extern "C" fn(Component,*const u32,usize,*mut f64)->c_int;
    type SetReal=unsafe extern "C" fn(Component,*const u32,usize,*const f64)->c_int;
    type Step=unsafe extern "C" fn(Component,f64,f64,c_int)->c_int;
    let instantiate=sym!("fmi2Instantiate",Instantiate); let free_instance=sym!("fmi2FreeInstance",FreeInstance);
    let setup=sym!("fmi2SetupExperiment",Setup); let enter=sym!("fmi2EnterInitializationMode",Simple); let exit=sym!("fmi2ExitInitializationMode",Simple);
    let set=sym!("fmi2SetReal",SetReal); let get=sym!("fmi2GetReal",Real); let step=sym!("fmi2DoStep",Step); let terminate=sym!("fmi2Terminate",Simple);
    let mut uri=String::from("file://");
    for &b in root.join("resources").as_os_str().as_bytes() { if b.is_ascii_alphanumeric() || b"/-._~".contains(&b) { uri.push(b as char); } else { uri.push_str(&format!("%{b:02X}")); } }
    let uri=CString::new(uri).unwrap();
    let cb=Callbacks { logger:Some(fmi_logger), allocate:Some(calloc), free:Some(free), step_finished:None, environment:ptr::null_mut() };
    let c=unsafe { instantiate(c"rust-feedthrough".as_ptr(),1,c"{37B954F1-CC86-4D8F-B97F-C7C36F6670D2}".as_ptr(),uri.as_ptr(),&cb,0,0) };
    if c.is_null() { return Err("fmi2Instantiate failed".into()); }
    let instance=Instance { c, free:free_instance };
    unsafe {
        status("setup",setup(c,0,0.0,0.0,1,1.0))?; status("enter initialization",enter(c))?; status("exit initialization",exit(c))?;
        // Constant input is held across each step; output is compared at the same communication point.
        status("set real",set(c,&7,1,&2.0))?;
        status("doStep",step(c,0.0,1.0,1))?;
        let mut value=0.0; status("get real",get(c,&8,1,&mut value))?;
        if !value.is_finite() || (value-2.0).abs()>1e-12 { let _=terminate(c); return Err(format!("wrong output {value}")); } // statuses were OK, so fmi2Terminate is allowed
        println!("t=1 output={value}"); status("terminate",terminate(c))?;
    }
    drop(instance); drop(lib); Ok(())
}
fn main() { let args:Vec<_>=std::env::args_os().collect(); if args.len()!=2 { eprintln!("usage: fmi2-feedthrough EXTRACTED_FMU_DIR"); std::process::exit(2); } if let Err(e)=run(Path::new(&args[1])) { eprintln!("{e}"); std::process::exit(1); } }
