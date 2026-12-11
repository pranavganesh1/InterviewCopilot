import { useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { requestLeave } from "../lib/leaveGuard";
import ThemeToggle from "./ThemeToggle";
import UserAvatar from "./UserAvatar";

type LeaveEvent = { preventDefault: () => void; currentTarget: HTMLElement };

const NAV = [
  { href: "/", label: "Overview", end: true },
  { href: "/tracks", label: "Tracks" },
  { href: "/onboarding", label: "Onboarding" },
  { href: "/prepare", label: "Prepare" },
  { href: "/progress", label: "Progress" },
  { href: "/readiness", label: "Career Readiness" },
  { href: "/concept-studio", label: "Concept Studio", soon: true },
] as const;

function guardHref(href: string, event: LeaveEvent, after?: () => void) {
  if (requestLeave({ kind: "href", href, focus: event.currentTarget })) {
    event.preventDefault();
    return;
  }
  after?.();
}

function here(pathname: string, href: string) {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

function desktopClass(active: boolean) {
  return `relative z-10 flex h-full items-center gap-1.5 px-2.5 text-[14px] transition-colors duration-200 min-[1440px]:px-3 min-[1440px]:text-[15px] ${
    active ? "font-medium text-[#166534]" : "text-[#111111] hover:text-[#166534]"
  }`;
}

function mobileClass(active: boolean) {
  return `block border-l-2 px-3 py-2 text-[15px] transition-colors duration-200 ${
    active ? "border-[#166534] font-medium text-[#166534]" : "border-transparent text-[#111111] hover:text-[#166534]"
  }`;
}

function ComingSoon() {
  return (
    <span className="rounded-sm bg-[#FEF9C3] px-1.5 py-0.5 text-[10px] font-medium leading-none text-[#111111]">
      Coming Soon
    </span>
  );
}

function BrandMark() {
  return (
    <svg viewBox="0 0 32 32" className="h-8 w-8 shrink-0" aria-hidden>
      <rect width="32" height="32" rx="8" fill="#166534" />
      <path d="M8 12.5h16M8 17h11" fill="none" stroke="#ffffff" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M8 21.5h7" fill="none" stroke="#FACC15" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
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
        className="px-2 text-[14px] text-[#111111] transition-colors duration-200 hover:text-[#166534]"
      >
        {label}
      </button>
      {open && (
        <div id={panelId} role="menu" className="absolute right-0 z-40 mt-2 w-52 border border-[#E5E7EB] bg-white py-1">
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
      className="block px-3 py-2 text-sm text-[#111111] transition-colors duration-200 hover:bg-[#F0FDF4] hover:text-[#166534]"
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
  const navRef = useRef<HTMLElement>(null);
  const indicatorRef = useRef<HTMLSpanElement>(null);
  const profileOpen = openMenu === "profile";

  useLayoutEffect(() => {
    const nav = navRef.current;
    const indicator = indicatorRef.current;
    if (!nav || !indicator) return;

    const place = () => {
      const active = nav.querySelector<HTMLElement>("[aria-current='page'] [data-nav-label]");
      if (!active) {
        indicator.style.opacity = "0";
        return;
      }
      const navBox = nav.getBoundingClientRect();
      const box = active.getBoundingClientRect();
      indicator.style.opacity = "1";
      indicator.style.left = `${box.left - navBox.left}px`;
      indicator.style.width = `${box.width}px`;
    };

    place();
    const observer = new ResizeObserver(place);
    observer.observe(nav);
    window.addEventListener("resize", place);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", place);
    };
  }, [pathname]);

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
  const onHistory = pathname === "/profile" && hash === "#history";

  return (
    <header ref={barRef} className="sticky top-0 z-30 border-b border-[#E5E7EB] bg-white text-[#111111]">
      <div className="flex h-[68px] items-center xl:grid xl:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] xl:items-stretch">
        <div className="flex min-w-0 items-center gap-3 self-center pl-3 sm:gap-4 sm:pl-6">
          <Link
            to="/"
            onClick={(event) => guardHref("/", event, close)}
            aria-label="InterviewCopilot"
            className="flex shrink-0 items-center gap-2.5"
          >
            <BrandMark />
            <span className="hidden text-[15px] font-semibold tracking-tight text-[#111111] sm:inline">InterviewCopilot</span>
          </Link>
          <span className="hidden h-6 w-px bg-[#E5E7EB] xl:block" aria-hidden />
          <NavLink
            to="/onboarding"
            onClick={(event) => guardHref("/onboarding", event, close)}
            className={({ isActive }) =>
              `text-[14px] transition-colors duration-200 xl:hidden ${mobileOpen ? "max-xl:hidden" : ""} ${
                isActive ? "font-medium text-[#166534]" : "text-[#111111] hover:text-[#166534]"
              }`
            }
          >
            Onboarding
          </NavLink>
        </div>

        <nav ref={navRef} className="relative hidden h-full items-stretch xl:flex" aria-label="Primary">
          {NAV.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              end={"end" in item ? item.end : undefined}
              data-testid={item.href === "/concept-studio" ? "nav-concept-studio-header" : undefined}
              onClick={(event) => guardHref(item.href, event, close)}
              className={({ isActive }) => desktopClass(isActive)}
            >
              <span data-nav-label>{item.label}</span>
              {"soon" in item ? <ComingSoon /> : null}
            </NavLink>
          ))}
          <span
            ref={indicatorRef}
            className="nav-indicator pointer-events-none absolute bottom-0 h-0.5 bg-[#166534] opacity-0"
            aria-hidden
          />
        </nav>

        <div className="ml-auto flex items-center gap-2 self-center pr-3 sm:gap-3 sm:pr-6 xl:ml-0 xl:justify-self-end">
          {user.is_admin && (
            <span className="hidden xl:inline-flex">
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
          <ThemeToggle className="hidden text-[#111111] sm:grid" />
          <span className="hidden h-5 w-px bg-[#E5E7EB] sm:block" aria-hidden />
          <button
            type="button"
            className="px-2 text-[14px] text-[#111111] transition-colors duration-200 hover:text-[#166534] xl:hidden"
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
              className="flex items-center gap-1 rounded-md p-1 transition-colors duration-200 hover:bg-[#F0FDF4] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#166534]"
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
                  className="block px-3 py-2 text-sm text-[#111111] transition-colors duration-200 hover:bg-[#F0FDF4] hover:text-[#166534]"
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
                  className="block w-full px-3 py-2 text-left text-sm text-[#111111] transition-colors duration-200 hover:bg-[#F0FDF4]"
                >
                  Sign out
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {mobileOpen && (
        <nav className="border-t border-[#E5E7EB] bg-white px-3 py-2 xl:hidden" aria-label="Mobile">
          {NAV.map((item) =>
            item.href === "/concept-studio" ? (
              <Link
                key={item.href}
                to={item.href}
                data-testid="nav-concept-studio"
                onClick={(event) => guardHref(item.href, event, close)}
                className={`flex items-center justify-between ${mobileClass(here(pathname, item.href))}`}
              >
                <span>Concept Studio</span>
                <ComingSoon />
              </Link>
            ) : (
              <Link
                key={item.href}
                to={item.href}
                onClick={(event) => guardHref(item.href, event, close)}
                className={mobileClass(here(pathname, item.href))}
              >
                {item.label}
              </Link>
            ),
          )}
          <Link
            to="/profile"
            onClick={(event) => guardHref("/profile", event, close)}
            className={mobileClass(false)}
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
