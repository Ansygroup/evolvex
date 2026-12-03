import Link from "next/link";

export default function NotFound() {
  return (
    <div className="head">
      <h1>Not found</h1>
      <p className="lede">
        Nothing at this address. <Link href="/">Go to System health</Link>
      </p>
    </div>
  );
}
