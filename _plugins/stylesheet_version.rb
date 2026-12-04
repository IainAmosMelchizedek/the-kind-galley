require "digest"

Jekyll::Hooks.register :site, :pre_render do |site|
  site.config["stylesheet_version"] = Digest::SHA256.file(
    File.join(site.source, "assets", "style.css")
  ).hexdigest[0, 16]
  site.config["profile_stylesheet_version"] = Digest::SHA256.file(
    File.join(site.source, "assets", "profile.css")
  ).hexdigest[0, 16]
end
