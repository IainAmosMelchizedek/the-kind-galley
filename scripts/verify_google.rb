require "digest"

source_path = "google5462567198b330d1.html"
output_path = File.join("_site", source_path)
expected_digest = "928611e5a1dfe210a310b77248be2645f16c4b408905c5fe83608c0db2ce1489"
expected_meta = '<meta name="google-site-verification" content="zaZms79SdYBxMzrCkqqgAqxLsBOt6brNUbDQh0c5QlU" />'

unless File.file?(source_path)
  abort "Google verification file missing: #{source_path}"
end
unless Digest::SHA256.file(source_path).hexdigest == expected_digest
  abort "Google verification file altered: #{source_path}"
end
unless File.file?(output_path) && File.binread(output_path) == File.binread(source_path)
  abort "Built Google verification file missing or changed: #{output_path}"
end

homepage = File.read(File.join("_site", "index.html"))
unless homepage.scan(expected_meta).length == 1
  abort "Built homepage must contain the exact Google verification tag once"
end

puts "Google Search Console verification assets passed."
