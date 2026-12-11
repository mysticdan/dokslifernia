use anyhow::{ensure, Context, Result};
use dokslifernia_core::{inspect_with_trust, MAX_BYTES};
use std::{
    io::{self, Read},
    process::ExitCode,
};

fn main() -> ExitCode {
    let self_check = std::env::args().nth(1).as_deref() == Some("--self-check");
    match run(self_check) {
        Ok(code) => code,
        Err(error) => {
            eprintln!("parser setup failed: {error:#}");
            ExitCode::from(1)
        }
    }
}

fn run(self_check: bool) -> Result<ExitCode> {
    let anchors = std::env::var("DOKSLIFERNIA_PARSER_ANCHORS").ok();
    restrict().context("Linux parser sandbox")?;
    if self_check {
        #[cfg(target_os = "linux")]
        check_denials()?;
        return Ok(ExitCode::SUCCESS);
    }
    let mut encoded = Vec::new();
    io::stdin()
        .lock()
        .take(MAX_BYTES as u64 + 1)
        .read_to_end(&mut encoded)?;
    let evidence = match inspect_with_trust(&encoded, anchors.as_deref()) {
        Ok(evidence) => evidence,
        Err(_) => return Ok(ExitCode::from(2)),
    };
    serde_json::to_writer(io::stdout().lock(), &evidence)?;
    Ok(ExitCode::SUCCESS)
}

#[cfg(target_os = "linux")]
fn check_denials() -> Result<()> {
    fn restricted<T>(result: io::Result<T>) -> bool {
        result.is_err_and(|error| error.raw_os_error() == Some(libc::EPERM))
    }
    ensure!(
        restricted(std::fs::File::open("/etc/passwd")),
        "filesystem guard did not return EPERM"
    );
    ensure!(
        restricted(std::net::TcpListener::bind("127.0.0.1:0")),
        "network guard did not return EPERM"
    );
    // Both calls have invalid arguments and cannot create or replace a process,
    // even if the filter is absent.
    ensure!(
        restricted(denied_syscall(libc::SYS_clone3)),
        "process creation guard did not return EPERM"
    );
    ensure!(
        restricted(denied_syscall(libc::SYS_execve)),
        "execution guard did not return EPERM"
    );
    Ok(())
}

#[cfg(target_os = "linux")]
fn denied_syscall(number: libc::c_long) -> io::Result<()> {
    // Null arguments make these probes side-effect free if the syscall is allowed.
    let null = std::ptr::null::<libc::c_void>();
    if unsafe { libc::syscall(number, null, 0 as libc::c_ulong, null) } == -1 {
        return Err(io::Error::last_os_error());
    }
    Ok(())
}

#[cfg(target_os = "linux")]
fn restrict() -> Result<()> {
    use seccompiler::{apply_filter, BpfProgram, SeccompAction, SeccompFilter};

    // Clear inherited descriptors before starting the parser. The three
    // standard descriptors are supervised by the parent process.
    if unsafe { libc::syscall(libc::SYS_close_range, 3u32, u32::MAX, 0u32) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    for (resource, max) in [
        (libc::RLIMIT_AS, 512 * 1024 * 1024),
        (libc::RLIMIT_CPU, 2),
        (libc::RLIMIT_CORE, 0),
        (libc::RLIMIT_FSIZE, 0),
        (libc::RLIMIT_NOFILE, 16),
    ] {
        let limit = libc::rlimit {
            rlim_cur: max,
            rlim_max: max,
        };
        // The pointer refers to an initialized limit and remains valid for the syscall.
        if unsafe { libc::setrlimit(resource, &limit) } != 0 {
            return Err(io::Error::last_os_error().into());
        }
    }
    // A self-contained decoder needs no filesystem access, network, descendants
    // or execution of other binaries. Its only data channels are its pipes.
    // prctl is variadic and this operation takes unsigned long arguments.
    if unsafe {
        libc::prctl(
            libc::PR_SET_NO_NEW_PRIVS,
            1 as libc::c_ulong,
            0 as libc::c_ulong,
            0 as libc::c_ulong,
            0 as libc::c_ulong,
        )
    } != 0
    {
        return Err(io::Error::last_os_error().into());
    }
    let syscalls = [
        libc::SYS_read,
        libc::SYS_write,
        libc::SYS_readv,
        libc::SYS_writev,
        libc::SYS_close,
        libc::SYS_fstat,
        libc::SYS_lseek,
        libc::SYS_ioctl,
        libc::SYS_fcntl,
        libc::SYS_brk,
        libc::SYS_mmap,
        libc::SYS_mprotect,
        libc::SYS_munmap,
        libc::SYS_mremap,
        libc::SYS_madvise,
        libc::SYS_clock_gettime,
        libc::SYS_gettimeofday,
        libc::SYS_futex,
        libc::SYS_getrandom,
        libc::SYS_sched_getaffinity,
        libc::SYS_getpid,
        libc::SYS_gettid,
        libc::SYS_getuid,
        libc::SYS_geteuid,
        libc::SYS_getgid,
        libc::SYS_getegid,
        libc::SYS_rt_sigaction,
        libc::SYS_rt_sigprocmask,
        libc::SYS_rt_sigreturn,
        libc::SYS_sigaltstack,
        libc::SYS_exit,
        libc::SYS_exit_group,
    ];
    let program: BpfProgram = SeccompFilter::new(
        syscalls
            .into_iter()
            .map(|number| (number, Vec::new()))
            .collect(),
        SeccompAction::Errno(libc::EPERM as u32),
        SeccompAction::Allow,
        std::env::consts::ARCH.try_into()?,
    )?
    .try_into()?;
    apply_filter(&program)?;
    Ok(())
}

#[cfg(not(target_os = "linux"))]
fn restrict() -> Result<()> {
    anyhow::bail!("the parser requires Linux")
}
