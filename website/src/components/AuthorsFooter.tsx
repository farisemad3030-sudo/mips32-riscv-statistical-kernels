import { researchData } from "../utils/dataHelpers";

export function AuthorsFooter() {
  return (
    <footer className="border-t border-[var(--border-subtle)] bg-[var(--bg-primary)] py-14">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[var(--accent-secondary)]">
              Research Team &amp; Credits
            </p>
            <h2 className="mt-1 font-display text-2xl font-bold text-[var(--text-primary)]">
              Authors &amp; Contributions
            </h2>
          </div>
          <p className="font-mono text-xs text-[var(--text-secondary)]">
            {researchData.meta.course} · Instructor: {researchData.meta.instructor}
          </p>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {researchData.meta.authors.map((author) => (
            <div key={author.name} className="panel-surface rounded-xl p-4">
              <div className="flex items-baseline justify-between gap-2">
                <div className="font-display text-base font-bold text-[var(--text-primary)]">{author.name}</div>
                {author.id && (
                  <span className="font-mono text-xs text-[var(--text-secondary)]">{author.id}</span>
                )}
              </div>
              <div className="mt-1 font-mono text-xs font-semibold text-[var(--accent-primary)]">{author.role}</div>
              <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{author.owned}</p>
            </div>
          ))}
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border-t border-[var(--border-subtle)] pt-6 text-xs text-[var(--text-secondary)]">
          <span>
            MIT License (original code &amp; website) · Verified on MARS 4.5, SPIM 8.0 (QtSPIM), and RARS 1.6.
          </span>
          <a
            href={researchData.meta.repo_url}
            target="_blank"
            rel="noreferrer"
            className="font-mono font-semibold text-[var(--accent-primary)] hover:underline"
          >
            farisemad3030-sudo/mips32-riscv-statistical-kernels
          </a>
        </div>
      </div>
    </footer>
  );
}
