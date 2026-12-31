export default function Match({ item }) {
  return (
    <div className="row">
      <strong className="score">{item.match_score}% match</strong>
      {item.match_reasons?.map((r) => (
        <span className="reason" key={r}>
          {r}
        </span>
      ))}
    </div>
  );
}
