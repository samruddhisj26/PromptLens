export default function EmptyState({ icon, message }: { icon?: string; message: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-slate-500">
      {icon && <span className="text-4xl mb-4 opacity-60">{icon}</span>}
      <p className="text-sm text-slate-500">{message}</p>
    </div>
  )
}
