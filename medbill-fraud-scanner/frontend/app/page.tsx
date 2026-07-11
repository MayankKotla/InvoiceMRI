import UploadForm from "@/components/UploadForm";

export default function HomePage() {
  return (
    <div className="max-w-5xl mx-auto px-6 py-16">
      <div className="text-center mb-10">
        <h1 className="text-3xl font-bold text-gray-900">
          Find out what's really wrong with your medical bill
        </h1>
        <p className="text-gray-600 mt-3 max-w-xl mx-auto">
          Upload an itemized bill. We'll explain every charge in plain English, check each one
          against real reference pricing, and flag anything worth asking your provider about.
        </p>
      </div>
      <UploadForm />
    </div>
  );
}
