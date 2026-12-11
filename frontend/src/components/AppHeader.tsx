import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { requestLeave } from "../lib/leaveGuard";
import ThemeToggle from "./ThemeToggle";
import UserAvatar from "./UserAvatar";

type LeaveEvent = { preventDefault: () => void; currentTarget: HTMLElement };

function guardHref(href: string, event: LeaveEvent, after?: () => void) {
  if (requestLeave({ kind: "href", href, focus: event.currentTarget })) {
    event.preventDefault();
    return;
  }
  after?.();
}

function itemClass(active: boolean) {
  return `items-center gap-1.5 whitespace-nowrap rounded-md px-2 py-1.5 text-[13px] text-[#111111] transition-colors duration-200 sm:px-2.5 ${
    active ? "bg-[#FEF9C3] font-medium" : "hover:bg-[#FEFCE8]"
  }`;
}

function ComingSoon() {
  return <span className="text-[10px] font-medium leading-none text-[#3f3f46]">Coming Soon</span>;
}

function Menu({
  label,
  open,
  onToggle,
  children,
}: {
  label: string;
  open: boolean;
  onToggle: () => void;
  children: ReactNode;
}) {
  const panelId = useId();
  return (
    <div className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={onToggle}
        className="inline-flex items-center rounded-md px-2.5 py-1.5 text-[13px] text-[#111111] transition-colors duration-200 hover:bg-[#FEFCE8]"
      >
        {label}
      </button>
      {open && (
        <div
          id={panelId}
          role="menu"
          className="absolute left-0 z-40 mt-2 w-52 border border-[#E5E7EB] bg-white py-1"
        >
          {children}
        </div>
      )}
    </div>
  );
}

function MenuLink({
  href,
  children,
  testId,
  onDone,
}: {
  href: string;
  children: ReactNode;
  testId?: string;
  onDone: () => void;
}) {
  return (
    <Link
      role="menuitem"
      to={href}
      data-testid={testId}
      onClick={(event) => guardHref(href, event, onDone)}
      className="block px-3 py-2 text-sm text-[#111111] transition-colors duration-200 hover:bg-[#FEFCE8]"
    >
      {children}
    </Link>
  );
}

export default function AppHeader() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const { pathname, hash } = useLocation();
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const barRef = useRef<HTMLElement>(null);
  const profileOpen = openMenu === "profile";

  useEffect(() => {
    if (!openMenu && !mobileOpen) return;
    const onDoc = (event: MouseEvent) => {
      if (!barRef.current?.contains(event.target as Node)) {
        setOpenMenu(null);
        setMobileOpen(false);
      }
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpenMenu(null);
        setMobileOpen(false);
      }
    };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [openMenu, mobileOpen]);

  if (!user) return null;

  const close = () => {
    setOpenMenu(null);
    setMobileOpen(false);
  };
  const toggle = (name: string) => setOpenMenu((current) => (current === name ? null : name));
  const onTracks = pathname === "/tracks" || pathname.startsWith("/tracks/");
  const onHistory = pathname === "/profile" && hash === "#history";
  const here = (href: string) => (href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`));

  return (
    <header ref={barRef} className="sticky top-0 z-30 border-b border-[#E5E7EB] bg-white text-[#111111]">
      <div className="flex h-16 w-full min-w-0 items-center gap-1 px-2 sm:px-4">
        <Link
          to="/"
          onClick={(event) => guardHref("/", event, close)}
          className="mr-1 flex shrink-0 items-center gap-1.5 sm:mr-3 sm:gap-2"
        >
          <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden>
            <path d="M9 4.5 5.2 19.5" fill="none" stroke="#166534" strokeWidth="2.4" strokeLinecap="round" />
            <path d="M17 4.5 13.2 19.5" fill="none" stroke="#65A30D" strokeWidth="2.4" strokeLinecap="round" />
          </svg>
          <span className="text-[13px] font-semibold tracking-tight text-[#111111] sm:text-[15px]">InterviewCopilot</span>
        </Link>

        <nav className="flex min-w-0 items-center" aria-label="Primary">
          <NavLink
            to="/"
            end
            onClick={(event) => guardHref("/", event, close)}
            className={({ isActive }) => `${itemClass(isActive)} hidden lg:inline-flex`}
          >
            Overview
          </NavLink>
          <NavLink
            to="/tracks"
            onClick={(event) => guardHref("/tracks", event, close)}
            className={`${itemClass(onTracks)} hidden lg:inline-flex`}
          >
            Tracks
          </NavLink>
          <NavLink
            to="/onboarding"
            onClick={(event) => guardHref("/onboarding", event, close)}
            className={({ isActive }) => `inline-flex ${itemClass(isActive)} ${mobileOpen ? "max-lg:hidden" : ""}`}
          >
            Onboarding
          </NavLink>
          <NavLink
            to="/concept-studio"
            data-testid="nav-concept-studio-header"
            onClick={(event) => guardHref("/concept-studio", event, close)}
            className={({ isActive }) => `${itemClass(isActive)} hidden lg:inline-flex`}
          >
            <span>Concept Studio</span>
            <ComingSoon />
          </NavLink>
          <NavLink
            to="/prepare"
            onClick={(event) => guardHref("/prepare", event, close)}
            className={({ isActive }) => `${itemClass(isActive)} hidden lg:inline-flex`}
          >
            Prepare
          </NavLink>
          <NavLink
            to="/progress"
            onClick={(event) => guardHref("/progress", event, close)}
            className={({ isActive }) => `${itemClass(isActive)} hidden lg:inline-flex`}
          >
            Progress
          </NavLink>
          <NavLink
            to="/readiness"
            onClick={(event) => guardHref("/readiness", event, close)}
            className={({ isActive }) => `${itemClass(isActive)} hidden lg:inline-flex`}
          >
            Career Readiness
          </NavLink>
          {user.is_admin && (
            <span className="hidden lg:inline-flex">
              <Menu label="Admin" open={openMenu === "admin"} onToggle={() => toggle("admin")}>
                <MenuLink href="/admin" onDone={close}>
                  Overview
                </MenuLink>
                <MenuLink href="/admin/providers" onDone={close}>
                  Providers
                </MenuLink>
                <MenuLink href="/admin/users" onDone={close}>
                  Users
                </MenuLink>
                <MenuLink href="/admin/quality" onDone={close}>
                  Quality
                </MenuLink>
                <MenuLink href="/admin/incidents" onDone={close}>
                  Incidents
                </MenuLink>
              </Menu>
            </span>
          )}
        </nav>

        <div className="ml-auto flex items-center gap-1">
          <ThemeToggle className="hidden text-[#111111] sm:grid" />
          <button
            type="button"
            className="rounded-md px-2.5 py-1.5 text-sm text-[#111111] transition-colors duration-200 hover:bg-[#FEFCE8] lg:hidden"
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileOpen}
            onClick={() => {
              setOpenMenu(null);
              setMobileOpen((value) => !value);
            }}
          >
            {mobileOpen ? "Close" : "Menu"}
          </button>
          <div className="relative">
            <button
              type="button"
              data-testid="nav-profile"
              aria-expanded={profileOpen}
              aria-haspopup="menu"
              aria-label="Account menu"
              onClick={() => {
                setMobileOpen(false);
                toggle("profile");
              }}
              className="flex items-center gap-0.5 rounded-md p-1 transition-colors duration-200 hover:bg-[#FEFCE8] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#166534]"
            >
              <UserAvatar name={user.name} email={user.email} pictureUrl={user.picture_url} />
              <svg
                viewBox="0 0 12 12"
                className={`h-3 w-3 text-[#111111] transition-transform duration-200 ${profileOpen ? "rotate-180" : ""}`}
                aria-hidden
              >
                <path d="M2.2 4.2 6 8l3.8-3.8" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
              </svg>
            </button>
            {profileOpen && (
              <div role="menu" className="absolute right-0 z-40 mt-2 w-56 border border-[#E5E7EB] bg-white py-1">
                <MenuLink href="/onboarding" onDone={close}>
                  Profile Vault
                </MenuLink>
                <MenuLink href="/profile" onDone={close}>
                  My Profile
                </MenuLink>
                <MenuLink href="/readiness" testId="nav-readiness" onDone={close}>
                  Career Readiness
                </MenuLink>
                <MenuLink href="/progress" onDone={close}>
                  Assessment History
                </MenuLink>
                <MenuLink href="/profile" onDone={close}>
                  Settings
                </MenuLink>
                <a
                  role="menuitem"
                  href="mailto:support@interviewcopilot.local"
                  className="block px-3 py-2 text-sm text-[#111111] transition-colors duration-200 hover:bg-[#FEFCE8]"
                  onClick={close}
                >
                  Help & Support
                </a>
                <ThemeToggle variant="menuitem" className="sm:hidden" />
                <div className="my-1 border-t border-[#E5E7EB]" />
                <button
                  role="menuitem"
                  type="button"
                  onClick={async (event) => {
                    const run = async () => {
                      close();
                      await signOut();
                      navigate("/");
                    };
                    if (requestLeave({ kind: "action", run, focus: event.currentTarget })) return;
                    await run();
                  }}
                  className="block w-full px-3 py-2 text-left text-sm text-[#111111] transition-colors duration-200 hover:bg-[#FEFCE8]"
                >
                  Sign out
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {mobileOpen && (
        <nav className="border-t border-[#E5E7EB] bg-white px-2 py-2 lg:hidden" aria-label="Mobile">
          <Link
            to="/"
            onClick={(event) => guardHref("/", event, close)}
            className={`block rounded-md px-3 py-2 text-sm transition-colors duration-200 ${
              here("/") ? "bg-[#FEF9C3] font-medium text-[#111111]" : "text-[#111111] hover:bg-[#FEFCE8]"
            }`}
          >
            Overview
          </Link>
          <Link
            to="/tracks"
            onClick={(event) => guardHref("/tracks", event, close)}
            className={`block rounded-md px-3 py-2 text-sm transition-colors duration-200 ${
              here("/tracks") ? "bg-[#FEF9C3] font-medium text-[#111111]" : "text-[#111111] hover:bg-[#FEFCE8]"
            }`}
          >
            Tracks
          </Link>
          <Link
            to="/onboarding"
            onClick={(event) => guardHref("/onboarding", event, close)}
            className={`block rounded-md px-3 py-2 text-sm transition-colors duration-200 ${
              here("/onboarding") ? "bg-[#FEF9C3] font-medium text-[#111111]" : "text-[#111111] hover:bg-[#FEFCE8]"
            }`}
          >
            Onboarding
          </Link>
          <Link
            to="/concept-studio"
            data-testid="nav-concept-studio"
            onClick={(event) => guardHref("/concept-studio", event, close)}
            className={`flex items-center justify-between rounded-md px-3 py-2 text-sm transition-colors duration-200 ${
              here("/concept-studio") ? "bg-[#FEF9C3] font-medium text-[#111111]" : "text-[#111111] hover:bg-[#FEFCE8]"
            }`}
          >
            <span>Concept Studio</span>
            <ComingSoon />
          </Link>
          <Link
            to="/prepare"
            onClick={(event) => guardHref("/prepare", event, close)}
            className={`block rounded-md px-3 py-2 text-sm transition-colors duration-200 ${
              here("/prepare") ? "bg-[#FEF9C3] font-medium text-[#111111]" : "text-[#111111] hover:bg-[#FEFCE8]"
            }`}
          >
            Prepare
          </Link>
          <Link
            to="/progress"
            onClick={(event) => guardHref("/progress", event, close)}
            className={`block rounded-md px-3 py-2 text-sm transition-colors duration-200 ${
              here("/progress") ? "bg-[#FEF9C3] font-medium text-[#111111]" : "text-[#111111] hover:bg-[#FEFCE8]"
            }`}
          >
            Progress
          </Link>
          <Link
            to="/readiness"
            onClick={(event) => guardHref("/readiness", event, close)}
            className={`block rounded-md px-3 py-2 text-sm transition-colors duration-200 ${
              here("/readiness") ? "bg-[#FEF9C3] font-medium text-[#111111]" : "text-[#111111] hover:bg-[#FEFCE8]"
            }`}
          >
            Career Readiness
          </Link>
          <Link
            to="/profile"
            onClick={(event) => guardHref("/profile", event, close)}
            className="block rounded-md px-3 py-2 text-sm text-[#111111] transition-colors duration-200 hover:bg-[#FEFCE8]"
          >
            Settings
          </Link>
          {user.is_admin && (
            <>
              <MenuLink href="/admin" onDone={close}>
                Admin
              </MenuLink>
              <MenuLink href="/admin/quality" onDone={close}>
                Quality
              </MenuLink>
            </>
          )}
        </nav>
      )}
      <span className="sr-only" data-active-history={onHistory ? "yes" : "no"} />
    </header>
  );
}
