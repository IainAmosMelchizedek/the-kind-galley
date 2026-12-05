require "yaml"
require "set"

allowed_collections = ["Quiches", "Soups & Stews", "Indian-Inspired", "Bowls", "Beyond the Pot"]
permalinks = Set.new
errors = []
Dir.glob("_recipes/*.md").sort.each do |path|
  contents = File.read(path)
  front_matter = contents.match(/\A---\s*\n(.*?)\n---\s*(?:\n|\z)/m)
  unless front_matter
    errors << "#{path}: missing YAML front matter"
    next
  end
  begin
    recipe = YAML.safe_load(front_matter[1], permitted_classes: [], aliases: false)
  rescue Psych::Exception => error
    errors << "#{path}: invalid YAML: #{error.message}"
    next
  end
  unless recipe.is_a?(Hash)
    errors << "#{path}: front matter must be a mapping"
    next
  end
  %w[title permalink].each do |field|
    errors << "#{path}: #{field} must be a nonempty string" unless recipe[field].is_a?(String) && !recipe[field].strip.empty?
  end
  if recipe.key?("yield")
    errors << "#{path}: yield must be a nonempty string when supplied" unless recipe["yield"].is_a?(String) && !recipe["yield"].strip.empty?
  end
  if recipe.key?("equipment")
    errors << "#{path}: equipment must be a nonempty string when supplied" unless recipe["equipment"].is_a?(String) && !recipe["equipment"].strip.empty?
  end
  %w[directions collections].each do |field|
    value = recipe[field]
    unless value.is_a?(Array) && !value.empty? && value.all? { |item| item.is_a?(String) && !item.strip.empty? }
      errors << "#{path}: #{field} must be a nonempty list of nonempty strings"
    end
  end
  if recipe.key?("ingredient_groups")
    groups = recipe["ingredient_groups"]
    if recipe.key?("ingredients")
      errors << "#{path}: use either ingredients or ingredient_groups, not both"
    end
    unless groups.is_a?(Array) && !groups.empty?
      errors << "#{path}: ingredient_groups must be a nonempty list"
    else
      groups.each_with_index do |group, index|
        unless group.is_a?(Hash) && group["heading"].is_a?(String) && !group["heading"].strip.empty?
          errors << "#{path}: ingredient_groups[#{index}] must have a nonempty heading"
          next
        end
        ingredients = group["ingredients"]
        unless ingredients.is_a?(Array) && !ingredients.empty? &&
               ingredients.all? { |item| item.is_a?(String) && !item.strip.empty? }
          errors << "#{path}: ingredient_groups[#{index}].ingredients must be a nonempty list of nonempty strings"
        end
      end
    end
  else
    ingredients = recipe["ingredients"]
    unless ingredients.is_a?(Array) && !ingredients.empty? &&
           ingredients.all? { |item| item.is_a?(String) && !item.strip.empty? }
      errors << "#{path}: ingredients must be a nonempty list of nonempty strings"
    end
  end
  if recipe["collections"].is_a?(Array)
    recipe["collections"].each do |collection|
      errors << "#{path}: unknown collection #{collection.inspect}" unless allowed_collections.include?(collection)
    end
  end
  permalink = recipe["permalink"]
  if permalink.is_a?(String)
    errors << "#{path}: permalink must be /recipes/<slug>/" unless permalink.match?(%r{\A/recipes/[a-z0-9]+(?:-[a-z0-9]+)*/\z})
    errors << "#{path}: duplicate permalink #{permalink}" unless permalinks.add?(permalink)
  end
  %w[notes next_time].each do |field|
    errors << "#{path}: #{field} must be a nonempty string when supplied" if recipe.key?(field) && (!recipe[field].is_a?(String) || recipe[field].strip.empty?)
  end
  if recipe["image"]
    image = recipe["image"]
    unless image.is_a?(String) && image.match?(%r{\A/images/[a-zA-Z0-9/ _-]+\.(?:jpg|jpeg|png|webp)\z}) && File.file?(image.delete_prefix("/"))
      errors << "#{path}: image must name an existing image under /images/"
    end
    errors << "#{path}: image_alt must describe the photo" unless recipe["image_alt"].is_a?(String) && !recipe["image_alt"].strip.empty?
  end
end
abort errors.join("\n") unless errors.empty?
puts "Recipe validation passed."
